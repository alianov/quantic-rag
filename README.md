# Quantic RAG

A fictional Northwind HR assistant for the Quantic MSAIE project. It combines the
AnythingLLM embedded chat widget, FastAPI, PostgreSQL/pgvector, and a bounded
LangChain tool-calling loop. Each answer allows at most **eight MCP tool calls
and 60 seconds**. The app shows policy citations, source snippets and tool traces.
Real AI chat is limited to **50 attempts per day across the whole app**, shared
by all users. The PostgreSQL counter survives restarts and resets at midnight in
Los Angeles. Failed AI attempts count; rejected or malformed requests make no
model call. The two 25-case operator trials also count toward this allowance.

Two example workflows cover PTO eligibility and remote-work requests. The agent
retrieves policy sections, checks fixed synthetic employee records and balances,
and can draft an HR email. It never sends email, approves requests or changes a
balance. The five tools run through FastMCP over stdio in the app container.
Generation uses `gemini-3.6-flash`; embeddings use `gemini-embedding-001` with
768 dimensions. Both use Google Cloud Vertex with Application Default
Credentials (ADC): generation in `global`, embeddings in `us-central1`.
Policy sources and attribution are in [corpus](corpus), with
synthetic employee fixtures in [mock_data](mock_data).

The Docker database setup reuses Tuttnauer RAG commit `5fb8b40`, including its
pinned pgvector image and restricted database roles. The UI reuses its licensed
AnythingLLM widget bundle. There is no Box, file manager or Keycloak service.

## Current status

The VM app is healthy and Caddy is running. Keyless Vertex ingestion published
**16 documents and 202 vectors of 768 dimensions**; native boot and metadata
isolation checks passed. The last live-model batch used release `51d90ad`, whose
[push CI passed](https://github.com/alianov/quantic-rag/actions/runs/41526285300).
The database and existing volume were preserved.

This remains a prototype with material citation and answer-completion limits.
Two recorded 25-attempt trials received AI semantic review: **5/25** and
**13/25** overall case passes; the second completed **19/25** workflows. Some
answers cite general policies for personal facts known only from HR tools, and
some answerable requests return no useful answer. The mixed-version second
trial is not a controlled before/after experiment. See the
[evaluation summary](evaluation/results/summary.md) for denominators and evidence.

A later fix for valid comma-grouped citations recovered three held responses in
a final-only replay, with all original citation guards retained. An explicit
unsent-email preview exposes the draft already
present in a tool result. Neither is a new live-generation trial or a rewrite
of the recorded scores.
All **50 daily attempts were used on 2026-11-02 in Los Angeles**, including
failures, with no reset or exemption. A 51st request was denied before MCP/model
work. The allowance renews at Los Angeles midnight.

The user confirmed proxied DNS and the two-email Cloudflare Access app/policy.
The app now has the Access issuer/audience, can fetch its signing keys, and
rejects missing or invalid login tokens with 401; its internal health check passes.
Native Caddy HTTPS is verified with a Let's Encrypt certificate. Main Access
protection is restored: the root, chat API, health and widget routes redirect to
login. Cloudflare Full (strict) is owner-confirmed. The owner configured a narrow
certificate-renewal Bypass app, but its HTTPS path still redirects to Access;
renewal routing needs correction. An authenticated reviewer/grader login remains
unverified. See the
[sanitized runtime proof](reviews/cloudflare-access-runtime-proof.json).
The human-recorded 7–10 minute demo is also pending. See [deployed.md](deployed.md)
for the handoff and [design-and-evaluation.md](design-and-evaluation.md) for the
design. Infrastructure success does not establish reliable HR advice or public
end-to-end acceptance; no zero-cost operation is promised.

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
export GOOGLE_CLOUD_PROJECT="YOUR_VERTEX_ENABLED_BILLED_PROJECT"
gcloud auth application-default login
gcloud auth application-default set-quota-project "$GOOGLE_CLOUD_PROJECT"
```

The override's `internal: false` is **local testing only**. Do not copy it to the
VM. Replace the project placeholder with your own billed, Vertex-enabled project
and authenticate an identity allowed to predict and use its services. The ADC
login stores local Google credentials outside the repository; never commit or
copy them into an image. No Gemini API key is required.

```sh
.venv/bin/python -m quantic.ingest
APP_ENV=local .venv/bin/uvicorn quantic.web:app \
  --host 127.0.0.1 --port 8041 --no-proxy-headers
```

Open http://127.0.0.1:8041. Ingestion needs working Vertex ADC and project quota. An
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

Database credentials are individual files outside the repository, never values
in Git, `.env`, image layers or command arguments. On the VM they are under the root-only
`/etc/quantic-rag/secrets` directory, with named read-only container mounts.

| Consumer | Secret files |
| --- | --- |
| PostgreSQL | `postgres_bootstrap_password` |
| Database role provisioning | Bootstrap, `database_migrator_password`, `database_runtime_password` |
| One-shot migrations | `database_migrator_password` |
| App and its MCP child; one-shot ingestion | `database_runtime_password` only |
| Caddy ingress | None |

Host root and the Docker daemon are trusted. The app never receives the bootstrap
or migrator password. `init-secrets.py` creates missing database password files
without printing or rotating existing values. Repeat provisioning after changing
role passwords; never delete a volume to rotate a password. Changing a bootstrap
password file does not rotate an existing database administrator password.

Production model calls use short-lived ADC from VM metadata, with no API-key or
service-account-key mount. The attached VM identity is
`quantic-rag-vertex@sturdy-yen-505700-j0.iam.gserviceaccount.com`, with the
`cloud-platform` OAuth scope. Its custom role
`quanticVertexCaller` on API project `funnelops-quantic-ai-20261101` grants only
`aiplatform.endpoints.predict` and `serviceusage.services.use`. The model API
project is billed to Druim Pacific LLC 1; the VM stays in FunnelOps. API usage,
VM, disk and static IP charges are separate.
The old dedicated Gemini API key was revoked, its Secret Manager version
disabled, and its staged key files removed.

Only app and ingestion join `model_egress`, whose host bridge is `br-quantic-ai`.
The app and Caddy also share an internal `proxy` network; Caddy uses its own
`edge_egress` network, and `vector_db` stays internal. The host-native
`quantic-metadata-firewall.service` is required before networking, DNS and Docker
start. Its rules
allow metadata identity access from the model bridge, allow TCP/UDP DNS port 53
from other container bridges, and deny their metadata token access. The guard
also denies nonroot host processes metadata HTTP/HTTPS, while preserving host
DNS, DHCP and time services. Host root remains trusted. Native boot and container
acceptance verified these boundaries on the VM; this does not establish correct
generation answers or workflow completion.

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
app release; migrations must remain compatible with app rollback. Generation
workflow validation and Cloudflare setup must complete before public acceptance.
