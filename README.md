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

Live app: [rag-quantic.druim.io](https://rag-quantic.druim.io/).
Sign-in uses Cloudflare Access; the owner configured the reviewer email allowlist.
Policy sources appear below each chat answer. **Tool run** sits below the chat
and starts folded for every new response, including clarification and limit
responses that made no tool calls. It records operations, not hidden reasoning.
Open **Compare PTO answers · 3 or 6 passages**, then click **PTO · 3 passages**
and **PTO · 6 passages**. Both generate a fresh answer to the same fixed Maya
question in the existing chat, with the same models and employee context. Each
run ignores earlier conversation, preloads exactly 3 or 6 policy passages through
one real MCP search, and prevents further policy searches or section expansion.
Employee tools, citation/freshness validation, the final checker and the eight-tool /
60-second bounds remain active. Tool run includes the retrieved text and actual
operations. Both generated answers use the normal 50-message daily allowance;
this experiment does not promise that six passages always improves an answer.
PTO replies separate **Calculator result** from **Company requirements**. The
calculator keeps the same charged dates, balance arithmetic and actual business
days of notice. Its existing employment, waiting-period and blackout flags remain;
it no longer decides the notice threshold or manager-approval requirement.
Those two requirements come from quoted, freshly retrieved governing policy text.
A calendar cross-reference is insufficient. Missing terms stay **UNKNOWN**;
an applicable notice threshold is compared with the actual notice, while required
approval stays **UNCONFIRMED** because this demo has no approval records.
The folded Tool run includes each accepted rule quote, source ID and assessment.
If model verification fails after a successful calculation, that calculation is
still shown with **UNKNOWN** requirements and the original failure/referral status;
no unverified policy conclusion is published.
The **Run an evaluation case · 25 questions** selector loads the existing case
catalog without its gold answers or grading rubrics. **Run selected case** starts
a fresh conversation with that case's exact employee context, including the
no-employee and unknown-employee tests, then sends its question through normal
chat. The new answer includes the usual Sources and folded Tool run. These live
runs use the daily chat allowance and are not automatically graded as passes.

The [latest full run](evaluation/results/full-2026-11-13-ff3961f/summary.md)
on deployed `ff3961f` passes **22/25** cases in separate AI reviews.
**Q17** correctly compares 42 inclusive days with the 30-day ceiling, but omits
the required company-device/VPN conditions despite retrieving them.
**Q18 and Q24** hit the 60-second deadline during final answer checking.
This batch needs those three cases fixed before claiming a clean submission run.
The original cases, corpus and fixtures were not changed; no retry replaces a failure.

Q11 returns **3 charged / 12 available / 9 projected** days, with notice assessed
from RAG as **MET (14 actual versus 10 required business days)** and approval
**REQUIRED but UNCONFIRMED**. Q25 returns an actual unsent approval-request draft
to Sam Kestrel, with no approval, sending or balance-change claim.

All 44 checked application files matched the deployed source before and after.
Existing CI passed all 148 tests on that exact application commit. This run used
25 normal reservations, taking the public counter from 0 to 25/50, with no quota
override, reset, refund or public-limit change. The repository remains private
until the final publication step. These are prototype measurements and AI
judgments, not human certification or an official grade.

The [previous complete batch](evaluation/results/full-2026-11-12-1ea4719/summary.md)
on `1ea4719` passed 23/25, with Q24/Q25 timeouts. Its
[separate two-case retry](evaluation/results/full-2026-11-12-1ea4719/retry-Q24-Q25/summary.md)
passed 2/2. Those historical results remain separate from the new batch and
do not establish a clean 25/25 run on the current release.

Historical results are preserved: the [first 12 November run](evaluation/results/full-2026-11-12-f223b1c/summary.md),
the [1694eac full run](evaluation/results/full-2026-11-12-1694eac/summary.md),
the [Q11 confirmation](evaluation/results/q11-confirmation-2026-11-11-f223b1c/summary.md),
the [7/8 targeted batch](evaluation/results/targeted-eight-2026-11-11-351d8f0/summary.md),
the [17/25 full baseline on older source](evaluation/results/rerun-2026-11-11-095a516/summary.md),
and the [2 November trials](evaluation/results/summary.md). No successful retry
replaces a failed record.

The [first targeted rerun](evaluation/results/targeted-eight-2026-11-11-b3c1418/summary.md)
on `b3c1418` passed **6/8** cases. Q18 lost an answer to paragraph formatting;
Q24 safely refused but skipped useful guidance. Those failures remain recorded.
The [second targeted rerun](evaluation/results/targeted-eight-2026-11-11-ff2f5ca/summary.md)
on `ff2f5ca` also passed **6/8**. Q15 confused accrual with permission to use PTO;
Q24 added an unsupported Workday process for balance changes.
The [third targeted rerun](evaluation/results/targeted-eight-2026-11-11-e8bb9ec/summary.md)
on `e8bb9ec` passed **5/8**. Its checker lost employee-record attribution in Q11,
returned an uncited paragraph in Q20 and attached a policy citation to an app
limitation in Q24. The [fourth targeted rerun](evaluation/results/targeted-eight-2026-11-11-ed39cad/summary.md)
on `ed39cad` passed **6/8**. Q15 omitted the missing contractor agreement and HR
referral; Q20 received an upstream Google 504. Its raw record remains unchanged.
The [fifth targeted rerun](evaluation/results/targeted-eight-2026-11-11-a25a1f4/summary.md)
on `a25a1f4` passed **6/8**. The missing-agreement referral now passes. Q11 omitted
personal waiting-period and blackout outcomes; Q25 asked for an employee despite
a valid selection and never prepared the draft. Both failures remain in the raw record.

The [sixth targeted rerun](evaluation/results/targeted-eight-2026-11-11-7483265/summary.md)
on `7483265` passed **6/8**. Q11 now includes the personal checks and Q25 creates
the correct unsent draft, but Q20 hits the overall 60-second deadline and Q25
adds a calendar citation that does not support its no-PTO-charge sentence.
The separate one-case Q20 retry is retained alongside the complete run.

Selected employee context is supplied by the app when omitted from model
arguments; explicit conflicting IDs remain blocked. Each checked policy claim
requires one directly supporting section, with separate claims for different
sections. Native schema cardinality and a fail-closed renderer enforce that
shape; live semantic review checks whether the chosen section supports its text.
The five public MCP tools, eight-call limit, 60-second deadline and single
evidence check remain unchanged. Original failed runs and isolated retries
remain available without substituting successful records.

The widget uses server-sent events: a safe progress message appears as soon as
the request is validated and the conversation is locked. The verified answer and
its Sources replace that message when ready. Unchecked model text is not
streamed, and final-answer latency is unchanged by this transport change.

Section reads use retrieved source IDs, generation has one native transient retry,
and readiness uses aligned deadlines.
The five tools, draft-only actions, source freshness, employee binding and shared
50-attempt public daily allowance remain in place.

Native keyless Vertex ingestion and the origin deployment were verified. Grader
GitHub access and the human-recorded **7–10 minute demo** remain pending. See
[deployed.md](deployed.md) for access, TLS and handoff details and
[design-and-evaluation.md](design-and-evaluation.md) for the architecture.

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
