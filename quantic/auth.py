"""Cloudflare Access identity; no unverified identity headers or production bypass."""
import ipaddress
from functools import lru_cache
import os
import re
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
import jwt


def local_request(request: Request) -> bool:
    if os.getenv("APP_ENV", "production") != "local":
        return False
    try:
        return bool(request.client and ipaddress.ip_address(request.client.host).is_loopback
                    and request.url.hostname in {"localhost", "127.0.0.1", "::1"})
    except ValueError:
        return False


def public_origin(request: Request) -> str:
    origin = os.getenv("PUBLIC_ORIGIN", "https://rag-quantic.druim.io").rstrip("/")
    if local_request(request):
        return f"{request.url.scheme}://{request.url.netloc}"
    parsed = urlsplit(origin)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.path or parsed.query
            or parsed.fragment or parsed.username or parsed.password):
        raise HTTPException(503, "Application origin is not configured correctly")
    return origin


@lru_cache(maxsize=4)
def signing_keys(team: str):
    return jwt.PyJWKClient(f"https://{team}/cdn-cgi/access/certs", cache_keys=True, timeout=5)


def current_user(request: Request) -> dict:
    if local_request(request):
        return {"sub": "local-demo", "email": "local@example.invalid"}
    team = os.getenv("CF_ACCESS_TEAM_DOMAIN", "").removeprefix("https://").rstrip("/")
    audience = os.getenv("CF_ACCESS_AUD", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.cloudflareaccess\.com", team) or not audience:
        raise HTTPException(503, "Cloudflare Access is not configured")
    token = request.headers.get("cf-access-jwt-assertion", "")
    if not token or len(token) > 16384:
        raise HTTPException(401, "Sign in through Cloudflare Access")
    try:
        key = signing_keys(team).get_signing_key_from_jwt(token).key
        claims = jwt.decode(token, key, algorithms=["RS256"], audience=audience,
                            issuer=f"https://{team}", options={"require": ["exp", "iat", "sub"]})
        if (not isinstance(claims.get("sub"), str) or not claims["sub"].strip()
                or not isinstance(claims.get("email"), str) or not claims["email"].strip()):
            raise jwt.InvalidTokenError("Missing email")
        return {"sub": claims["sub"], "email": claims["email"]}
    except jwt.PyJWTError:
        raise HTTPException(401, "Cloudflare Access session is invalid or expired") from None
    except (OSError, ValueError):
        raise HTTPException(503, "Cloudflare identity verification is temporarily unavailable") from None


def write_user(request: Request) -> dict:
    user = current_user(request)
    if request.headers.get("origin") != public_origin(request):
        raise HTTPException(403, "Request origin does not match the application")
    return user
