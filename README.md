# Quantic RAG

A fictional Northwind HR assistant for the Quantic MSAIE project. It combines the
AnythingLLM embedded chat widget, FastAPI, PostgreSQL/pgvector, and a bounded
LangChain tool-calling loop. Each answer allows at most **eight MCP tool calls
and 60 seconds**. The app shows policy citations, source snippets and tool traces.

Two example workflows cover PTO eligibility and remote-work requests. The agent
retrieves policy sections, checks fixed synthetic employee records and balances,
and can draft an HR email. It never sends email, approves requests or changes a
balance. The five tools run through FastMCP over stdio in the app container.
Generation uses `gemini-3.6-flash`; embeddings use `gemini-embedding-001` with
768 dimensions. Policy sources and attribution are in [corpus](corpus), with
synthetic employee fixtures in [mock_data](mock_data).

The Docker database setup reuses Tuttnauer RAG commit `5fb8b40`, including its
pinned pgvector image and restricted database roles. The UI reuses its licensed
AnythingLLM widget bundle. There is no Box, file manager or Keycloak service.

## Current status

The application, migrations, ingestion, tests and deployment script are present.
The existing VM database and volume have been preserved. At the last live
embedding check, Google returned **HTTP 402: prepaid wallet funding required**.
The user has been asked to fund it; live ingestion and real-model evaluation
remain blocked until a successful retry. A billed API project does not by itself
establish usable model quota. No free-tier availability is assumed.

Public deployment, HTTPS, Cloudflare login and end-to-end acceptance are still
pending. See [deployed.md](deployed.md) for the current host and DNS handoff, and
[design-and-evaluation.md](design-and-evaluation.md) for the design and evaluation
method. No live evaluation scores are claimed.

## Run locally

Use Python 3.13 and Docker Compose v2. This recipe starts a separate local
PostgreSQL volume and runs Python on the host. It temporarily publishes the DB
only on `127.0.0.1`; the production Compose configuration publishes no DB port.
Keep the commands in one terminal and use an unused local port 5432.

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export QUANTIC_LOCAL_DIR="$(mktemp -d "${TMPDIR:-/tmp}/quantic-rag-local.XXXXXX")"
export QUANTIC_SECRET_DIR="$QUANTIC_LOCAL_DIR/secrets"
.venv/bin/python scripts/init-secrets.py
cat > "$QUANTIC_LOCAL_DIR/compose.local.yaml" <<'YAML'
services:
  postgres:
    ports: ["127.0.0.1:5432:5432"]
networks:
  vector_db:
    internal: false
YAML
dc() { docker compose -p quantic-rag-local -f compose.yaml -f "$QUANTIC_LOCAL_DIR/compose.local.yaml" "$@"; }
dc up -d --wait postgres
dc run --rm database_bootstrap
export DATABASE_HOST=127.0.0.1 DATABASE_PORT=5432 DATABASE_NAME=quantic_rag
DATABASE_MIGRATOR_PASSWORD_FILE="$QUANTIC_SECRET_DIR/database_migrator_password" \
  .venv/bin/python -m quantic.migrate
export DATABASE_PASSWORD_FILE="$QUANTIC_SECRET_DIR/database_runtime_password"
export GEMINI_API_KEY_FILE="$QUANTIC_SECRET_DIR/gemini_api_key"
```

The override's `internal: false` is **local testing only**. Do not copy it to the
VM. Provide the Gemini key as the named file below; the prompt hides input and
the value is never a shell argument. Its parent directory is owner-only.

```sh
.venv/bin/python - <<'PY'
from getpass import getpass
import os
from pathlib import Path
key = getpass("Gemini API key: ").strip()
if not key or "\n" in key or "\r" in key:
    raise SystemExit("Expected one nonempty line")
path = Path(os.environ["GEMINI_API_KEY_FILE"])
with path.open("x") as stream:
    stream.write(key + "\n")
path.chmod(0o444)
PY
.venv/bin/python -m quantic.ingest
APP_ENV=local .venv/bin/uvicorn quantic.web:app \
  --host 127.0.0.1 --port 8041 --no-proxy-headers
```

Open http://127.0.0.1:8041. Ingestion needs a usable funded API credential. An
empty index reports unavailable at `/health`; parsing alone can be checked with
`.venv/bin/python -m quantic.ingest --check` without API calls.

`APP_ENV=local` permits login bypass only when both the actual client address
and requested hostname are loopback. A request sent through Docker's published
port arrives from a bridge address, so it correctly fails this check. Use the
host-Python command above for local chat. Production requires verified Cloudflare
Access JWTs; plain identity headers are never sufficient.

Stop the local DB with `dc stop postgres`. Keep the generated secret directory
to reuse that local volume: new passwords do not match a previously initialized
volume. Neither local shutdown nor deployment deletes the existing VM database.

## Secret boundaries

Credentials are individual files outside the repository, never values in Git,
`.env`, image layers or command arguments. On the VM they are under the root-only
`/etc/quantic-rag/secrets` directory, with named read-only container mounts.

| Consumer | Secret files |
| --- | --- |
| PostgreSQL | `postgres_bootstrap_password` |
| Database role provisioning | Bootstrap, `database_migrator_password`, `database_runtime_password` |
| One-shot migrations | `database_migrator_password` |
| App and its MCP child; one-shot ingestion | `database_runtime_password`, `gemini_api_key` |
| Caddy ingress | None |

Host root and the Docker daemon are trusted. The app never receives the bootstrap
or migrator password. `init-secrets.py` creates missing database password files
without printing or rotating existing values. Repeat provisioning after changing
role passwords; never delete a volume to rotate a password. Changing a bootstrap
password file does not rotate an existing database administrator password.

The provider key is held in Secret Manager as `quantic-rag-gemini-api-key` and in
its VM file for app/ingest mounts. The VM has no service account and does not
fetch credentials automatically. API project `funnelops-quantic-ai-20261101` is
linked to the active Druim Pacific LLC 1 billing account with the user's approval.
The VM stays in FunnelOps.
API usage, VM, disk and static IP charges are separate.

## Checks and deployment

```sh
.venv/bin/python scripts/check-infra.py
.venv/bin/python -m unittest discover -s tests
node --check static/chat.js
```

The infrastructure check renders Compose without live credentials. Tests use
fake model responses for repeatable offline checks and exercise real MCP stdio;
SQL integration checks additionally need `QUANTIC_TEST_DATABASE=1` and the local
runtime database settings. See [evaluation/README.md](evaluation/README.md) for
real-model runs and the separate review of answer quality.

GitHub CI runs tests and builds the image. An authorized operator deploys through
IAP after the latest push CI run for the **exact committed revision** succeeds:

```sh
python3 scripts/deploy.py --account=support@funnelops.cv --edge
```

The script uploads only committed source, builds a versioned app image, migrates,
ingests and waits for health before selecting the new release. CI has no VM
administrator role. Deployment retains the PostgreSQL volume and the previous
app release; migrations must remain compatible with app rollback. Funding and
Cloudflare setup must be completed before public acceptance can pass.
