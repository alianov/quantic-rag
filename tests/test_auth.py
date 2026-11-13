import os
import time
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
import jwt
from starlette.requests import Request

from quantic import auth


def request(headers=None, client="127.0.0.1", host="localhost"):
    return Request({"type": "http", "scheme": "http", "server": (host, 80), "path": "/",
                    "query_string": b"", "client": None if client is None else (client, 1234),
                    "headers": [(b"host", host.encode()), *[(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()]]})


class AccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.claims = {"sub": "person-1", "email": "reviewer@example.invalid", "aud": "quantic-audience",
                      "iss": "https://quantic-test.cloudflareaccess.com", "iat": int(time.time()), "exp": int(time.time()) + 300}

    def setUp(self):
        self.env = patch.dict(os.environ, {"APP_ENV": "production", "CF_ACCESS_TEAM_DOMAIN": "quantic-test.cloudflareaccess.com",
                                          "CF_ACCESS_AUD": "quantic-audience", "PUBLIC_ORIGIN": "https://rag-quantic.druim.io"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def token(self, **changes):
        return jwt.encode({**self.claims, **changes}, self.key, algorithm="RS256")

    def test_verified_identity_and_invalid_claims(self):
        with patch.object(auth, "signing_keys") as client:
            client.return_value.get_signing_key_from_jwt.return_value.key = self.key.public_key()
            result = auth.current_user(request({"cf-access-jwt-assertion": self.token()}))
            self.assertEqual(result, {"sub": "person-1", "email": "reviewer@example.invalid"})
            for changes in ({"aud": "other-app"}, {"iss": "https://evil.invalid"}, {"exp": 1}, {"email": ""}, {"sub": ""}):
                with self.subTest(changes=changes), self.assertRaises(HTTPException) as caught:
                    auth.current_user(request({"cf-access-jwt-assertion": self.token(**changes)}))
                self.assertEqual(caught.exception.status_code, 401)

    def test_rejects_wrong_signature_and_unsigned_identity_headers(self):
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        with patch.object(auth, "signing_keys") as client:
            client.return_value.get_signing_key_from_jwt.return_value.key = other.public_key()
            with self.assertRaises(HTTPException) as caught:
                auth.current_user(request({"cf-access-jwt-assertion": self.token()}))
            self.assertEqual(caught.exception.status_code, 401)
        with self.assertRaises(HTTPException) as caught:
            auth.current_user(request({"cf-access-authenticated-user-email": "admin@example.invalid"}))
        self.assertEqual(caught.exception.status_code, 401)

    def test_signed_token_requires_each_identity_and_time_claim(self):
        with patch.object(auth, "signing_keys") as client:
            client.return_value.get_signing_key_from_jwt.return_value.key = self.key.public_key()
            for missing in ("exp", "iat", "sub", "email"):
                claims = {key: value for key, value in self.claims.items() if key != missing}
                token = jwt.encode(claims, self.key, algorithm="RS256")
                with self.subTest(missing=missing), self.assertRaises(HTTPException) as caught:
                    auth.current_user(request({"cf-access-jwt-assertion": token}))
                self.assertEqual(caught.exception.status_code, 401)

    def test_oversized_token_is_rejected_before_key_lookup(self):
        with patch.object(auth, "signing_keys") as client:
            with self.assertRaises(HTTPException) as caught:
                auth.current_user(request({"cf-access-jwt-assertion": "x" * 16385}))
            self.assertEqual(caught.exception.status_code, 401)
            client.assert_not_called()
        with patch.object(auth, "signing_keys", side_effect=jwt.InvalidTokenError) as client:
            with self.assertRaises(HTTPException):
                auth.current_user(request({"cf-access-jwt-assertion": "x" * 16384}))
            client.assert_called_once()

    def test_missing_config_is_closed(self):
        with patch.dict(os.environ, {"CF_ACCESS_AUD": ""}):
            with self.assertRaises(HTTPException) as caught:
                auth.current_user(request())
        self.assertEqual(caught.exception.status_code, 503)
        with patch.dict(os.environ, {"CF_ACCESS_TEAM_DOMAIN": "quantic-test.cloudflareaccess.com"}, clear=True):
            with self.assertRaises(HTTPException) as caught:
                auth.current_user(request())
            self.assertEqual(caught.exception.status_code, 503)

    def test_normalized_team_and_provider_failure(self):
        with patch.dict(os.environ, {"CF_ACCESS_TEAM_DOMAIN": "https://quantic-test.cloudflareaccess.com/"}), patch.object(auth, "signing_keys") as client:
            client.return_value.get_signing_key_from_jwt.return_value.key = self.key.public_key()
            self.assertEqual(auth.current_user(request({"cf-access-jwt-assertion": self.token()}))["sub"], "person-1")
            with patch.dict(os.environ, {"CF_ACCESS_TEAM_DOMAIN": "quantic-test.cloudflareaccess.comX"}):
                with self.assertRaises(HTTPException) as caught:
                    auth.current_user(request({"cf-access-jwt-assertion": self.token()}))
                self.assertEqual(caught.exception.status_code, 503)
        for error in (OSError, ValueError):
            with self.subTest(error=error), patch.object(auth, "signing_keys", side_effect=error):
                with self.assertRaises(HTTPException) as caught:
                    auth.current_user(request({"cf-access-jwt-assertion": self.token()}))
                self.assertEqual(caught.exception.status_code, 503)

    def test_local_mode_requires_socket_and_hostname_loopback(self):
        with patch.dict(os.environ, {"APP_ENV": "local"}):
            for client, host in (("127.0.0.1", "localhost"), ("127.0.0.2", "127.0.0.1"), ("::1", "[::1]")):
                with self.subTest(client=client, host=host):
                    identity = auth.current_user(request(client=client, host=host))
                    self.assertEqual(identity["sub"], "local-demo")
                    self.assertIn("email", identity)
            for client, host in (("198.51.100.3", "localhost"), ("127.0.0.1", "public.example"),
                                 ("172.18.0.1", "localhost"), ("2001:db8::1", "[::1]"),
                                 ("not-an-ip", "localhost"), (None, "localhost")):
                with self.subTest(client=client, host=host):
                    self.assertFalse(auth.local_request(request(client=client, host=host)))
                    with self.assertRaises(HTTPException) as caught:
                        auth.current_user(request(client=client, host=host))
                    self.assertEqual(caught.exception.status_code, 401)

    def test_cross_origin_write_rejected(self):
        with patch.object(auth, "current_user", return_value={"sub": "person-1"}):
            for origin in ("https://evil.invalid", "null", ""):
                with self.assertRaises(HTTPException) as caught:
                    auth.write_user(request({"origin": origin}))
                self.assertEqual(caught.exception.status_code, 403)
            self.assertEqual(auth.write_user(request({"origin": "https://rag-quantic.druim.io"}))["sub"], "person-1")

    def test_production_origin_requires_configuration(self):
        with patch.dict(os.environ, {"PUBLIC_ORIGIN": ""}):
            with self.assertRaises(HTTPException) as caught:
                auth.public_origin(request())
            self.assertEqual(caught.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
