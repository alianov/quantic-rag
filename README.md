# Quantic RAG

An educational HR assistant for **Druim**, a fictional 120-person
employer with California and New York work locations. The handbook is a new,
AI-assisted adaptation of selected [Clef CC0 handbook](https://github.com/clef/handbook)
ideas plus original company rules and official state references. Exact attribution,
source revision, license and adaptation choices are in [sources.md](sources.md).

The corpus has **15 documents** in Markdown, HTML, TXT and PDF: 13 shared policies
and two state supplements. State rules override core policies on their stated
topics. These are educational examples, not a complete or legally approved handbook.

The app uses FastAPI, PostgreSQL/pgvector, five FastMCP tools and a bounded
LangChain loop. Generation uses `gemini-3.8-flash`; embeddings use
`gemini-embedding-001` at 768 dimensions. Production uses keyless Vertex ADC;
local development uses a Gemini API key from `.env`. Each answer
allows eight tool calls and 60 seconds. The normal shared allowance is 50 real AI
attempts a day, resetting at midnight in Los Angeles. Failed attempts count.

## Current status

Deployed at [rag-quantic.druim.io](https://rag-quantic.druim.io/) on `d20dc71` on 20 November 2026 after [exact-commit CI](https://github.com/alianov/quantic-rag/actions/runs/44821313377) passed. The existing VM in `sturdy-yen-505700-j0` uses Docker Engine 29.10.0 and Compose 5.8.0. PostgreSQL 15.20/pgvector 0.8.7 now runs on the patched Alpine image; both reported critical dependency findings are addressed. The exact running database image scanned with zero critical matches and no Go binaries. All 15 policies, 73 chunks, eight historical usage rows, owners, permissions and sequences were preserved by a verified logical restore. The old Debian volume and root-only backup remain available for recovery. Origin HTTPS, the metadata firewall, database health and five MCP tools passed. The app uses Python 3.13.18, Caddy 2.11.9 and Gemini 3.8 Flash with `LOW` thinking. A normal-allowance live Q01 answer returned the expected 20-day annual vacation benefit, no tenure tiers and a PTO citation in 24.78 seconds. The full 25-case evaluation was not rerun: the [historical full baseline](evaluation/results/druim-2026-11-13-20c7981/summary.md) remains 23/25 on its original release, and the [historical Q15/Q16 rerun](evaluation/results/druim-q15-q16-2026-11-13-4a01ca1/summary.md) remains 2/2.

Policy search and section expansion are limited to core plus the selected
employee's recorded CA/NY work state. The server supplies that scope; a model or
proposed travel destination cannot switch it. Without a selected employee, a
general CA/NY comparison can search each state explicitly. Missing employee work
state needs clarification. Other-state and local-law rules need HR review.

The vacation calculator handles schedules, holidays, balances, raw service days
and actual advance notice. Eligibility, required notice and approval rules come
from freshly retrieved text. There is no hard-coded vacation waiting period or
department blackout. Sick/safe/prenatal leave uses separate policy rules and has
no personal balance calculator. The assistant never sends, approves or changes a
balance. Sources, quoted policy requirements, operational Tool run and unsent
message drafts remain visible in the UI.
Answer drafts stream live while the model writes. The checked result replaces
the draft and is the only version saved in conversation history.

The 3/6-passage comparison uses one fixed Maya vacation request and
fresh generation; it is an experiment, with no promised answer-quality improvement.
The evaluation selector starts a fresh conversation with the selected new case.

## Latency

The [13 November 2026 backend baseline](evaluation/results/druim-2026-11-13-20c7981/summary.md#latency)
on `20c7981` measured the first **20 attempted requests**, including failures:

| Metric | Backend duration |
| --- | ---: |
| Median (p50) | 13.746 seconds |
| p95 (95% of attempts finished within this time) | 59.677 seconds |

These timings exclude browser and Cloudflare transport. Cold and warm starts
were not measured separately. This is a historical baseline, not a fresh
measurement of the current production release. Time to first streamed text
has not been measured.

## Documentation

- [Prompts](prompts/README.md) — assistant rules, evidence checks and tool instructions.
- [Evaluation](evaluation/README.md) — test cases, live runs and grading.
- [Mock employee data](mock_data/README.md) — fictional records and the fixed data snapshot.
- [Embedded chat widget](static/widget/README.md) — source, local changes and licensing.

## Environment presets

| Preset | Settings | Secrets and model access | Authentication |
| --- | --- | --- | --- |
| Local | Copy [.env.example](.env.example) to `.env` | Database passwords and `GEMINI_API_KEY` from `.env` | No Cloudflare login on localhost |
| Production | Copy [.env.production.example](.env.production.example) to the ignored `.env` (on the VM: `/etc/quantic-rag/.env`) | Database password files and Google Cloud Application Default Credentials (ADC) for Vertex AI | Verified Cloudflare Access JWT required |

The Make commands always use local mode and [compose.local.yaml](compose.local.yaml).
Production uses [compose.yaml](compose.yaml) and the deployment command below.

## Run locally

Install Python 3.13, Docker with Compose v2, GNU Make and [mkcert](https://github.com/FiloSottile/mkcert#installation). Start Docker, then run
these commands from the repository root:

```sh
mkcert -install  # One-time setup: trust mkcert's local certificate authority.
cp .env.example .env
# Set GEMINI_API_KEY in .env to your Gemini Developer API key.
make ingest
make run
```

Open [https://127.0.0.1:8041](https://127.0.0.1:8041). No Google Cloud login or
Cloudflare setup is needed locally. Both generation and embeddings use the
[Gemini Developer API](https://ai.google.dev/gemini-api/docs/api-key) with your key;
the app and database run on your computer. Model calls still require internet
access and API quota.

| Command | What it does |
| --- | --- |
| `make up` | Prepare and start the local database |
| `make ingest` | Prepare the local database and index new or changed documents |
| `make run` | Prepare the local database and serve HTTPS on port 8041 by default |
| `make cert` | Create missing localhost certificates with mkcert |
| `make shell` | Open an interactive SQL prompt for the local database |
| `make stop` | Stop the local database and keep its data |
| `make` | Show available commands |

`make run` and `make ingest` create `.venv`, install dependencies when needed,
start the local database and apply migrations. Ingestion skips unchanged source
versions. Run `make ingest` again after changing the corpus; `make run` does not
automatically call the embedding API. Until ingestion finishes, `/health` reports
unavailable. For parsing without API calls, use
`.venv/bin/python -m quantic.ingest --check` after the first setup.

Stop the app with **Ctrl+C**, then run `make stop` to stop the database.
The separate `quantic-rag-local` Docker volume keeps the index and daily AI usage
across restarts. Keep the database passwords in `.env` with that volume; changing
the bootstrap password alone does not rotate an existing database password.

Set `PORT` (app, default 8041) and `DATABASE_PORT` (DB, default 55441) in `.env`
if those ports are busy. `make run PORT=8042` also works. `make` lists commands.
`DATABASE_SUBNET` sets the local Docker network; its explicit small subnet avoids
Docker's default address-pool limit on busy development machines.
Use unquoted values in `.env`; it is loaded by Make, kept out of Git and made
readable only by your user when the database starts.

Python runs on the host so local login can check the actual loopback client.
Both local app and DB listen only on `127.0.0.1`. Local login bypass requires
both the actual client address and requested hostname to be loopback.

`make run` creates missing certificates for `localhost`, `127.0.0.1` and `::1`.
They stay outside the repository in `~/.local/share/quantic-rag/tls`; set
`LOCAL_TLS_DIR` in `.env` to use another directory. Existing certificate files
are reused. To renew an expired pair, remove `localhost.pem` and
`localhost-key.pem` from that directory, then run `make cert`.
HTTPS terminates in the host Python server, so loopback login checks still use
the actual client address. Production continues to use Caddy for HTTPS.

## Inspect the local SQL database

```sh
make shell
```

At the `quantic_rag=>` prompt, list tables and inspect their columns:

```psql
\dt app.*
\d app.policy_versions
\d app.policy_chunks
\x auto
```

Show the stored policies, document text and daily model usage:

```sql
SELECT document_id, title, jurisdiction, active
FROM app.policy_versions ORDER BY document_id;

SELECT section, content FROM app.policy_chunks
ORDER BY version_id, ordinal LIMIT 5;

SELECT * FROM app.daily_ai_usage ORDER BY usage_date DESC;
```

For every column of a table, use `SELECT * FROM app.policy_versions LIMIT 10;`
(replace the table name as needed). Vector rows can be wide; `\x auto` switches
to an expanded display when needed. `\q` exits the shell. `make shell` connects
to the separate local database as `quantic_runtime` and does not print passwords.

## Production configuration

Use [.env.production.example](.env.production.example) as the template for the
ignored `.env` (on the VM: `/etc/quantic-rag/.env`). Set `PUBLIC_ORIGIN`, `CF_ACCESS_TEAM_DOMAIN`,
`CF_ACCESS_AUD` and `GOOGLE_CLOUD_PROJECT` for the deployment. `QUANTIC_SECRET_DIR`
points to the database password files described below. Production publishes no
DB port and uses the VM's Google Cloud identity instead of a Gemini API key.
The app, ingestion and HTTPS edge read the URL and project from this file;
production Compose refuses to start if either value is missing.

Use the deployment command under **Checks and deployment**; `make run` and
`make ingest` are local development commands.

## Secret boundaries

In production, database credentials are individual files outside the repository,
never values in Git, `.env`, image layers or command arguments. Local development
reads passwords and `GEMINI_API_KEY` from the ignored `.env` file; Docker Compose
mounts database passwords as secrets for local database and role setup.
On the VM they are under the root-only
`/etc/quantic-rag/secrets` directory, with named read-only container mounts.

| Consumer | Secret files |
| --- | --- |
| PostgreSQL | `postgres_bootstrap_password` |
| Database role provisioning | Bootstrap, `database_migrator_password`, `database_runtime_password` |
| One-shot migrations | `database_migrator_password` |
| App and its MCP child; one-shot ingestion | `database_runtime_password` only |
| Caddy ingress | None |

Host root and the Docker daemon are trusted. In production, the app never
receives the bootstrap or migrator password. `init-secrets.py` creates missing
database password files without printing or rotating existing values. Repeat
provisioning after changing role passwords; never delete a volume to rotate a password. Changing a bootstrap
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
DNS, DHCP and time services. Host root remains trusted. The firewall must be verified in the deployment environment; offline tests do not establish live model or HR answer quality.

## Checks and deployment

VM provisioning uses Docker's [official signed stable APT repository](https://docs.docker.com/engine/install/ubuntu/), including Docker Engine, Compose, Buildx and containerd. The installer downloads replacement packages before removing installed Ubuntu Docker packages and preserves `/var/lib/docker` and `/var/lib/containerd`. App deployments rebuild without cached layers so installed dependencies are refreshed.

The 20 November 2026 container baseline pins Python 3.13.18 and Caddy 2.11.9 by image digest. `docker/postgres/Dockerfile` builds PostgreSQL 15.20/pgvector 0.8.7 from the pinned official Alpine 3.24 image and a checksum-verified pgvector source archive. Its libxml2 2.13.9 includes the upstream fix for [CVE-2026-6653](https://security-tracker.debian.org/tracker/CVE-2026-6653). The affected Go binary for [CVE-2025-68121](https://pkg.go.dev/vuln/GO-2026-4337) is removed; both official initialization helpers use Alpine's native `su-exec` to drop privileges. The build stage and compiler are not copied into the runtime image.

**Existing Debian databases require a logical restore into a new volume.** Do not attach the old Debian cluster directly to Alpine, even though PostgreSQL stays on major version 15: the C library and locale implementation differ. Stop app writes, take a custom-format `pg_dump --create` and `pg_dumpall --roles-only`, initialize a separate Alpine cluster, then restore roles and the database with errors treated as fatal. Initialization already creates `quantic_bootstrap`; omit only its duplicate `CREATE ROLE` statement while preserving its `ALTER ROLE` statements. Verify all app table rows/hashes, sequence values, owners, permissions and usage counters before setting `QUANTIC_POSTGRES_VOLUME` in the production environment. An existing environment missing this required setting fails Compose validation. Local Compose also uses a separate `postgres_alpine_data` volume, so restore existing local data before switching.

Keep the old volume and validated dump for recovery. After new writes, switching back to the old volume would lose those newer writes. App-only rollback must keep the new database image and volume. Deployment builds the database and app images, rejects any critical Trivy match before stopping the app, then provisions PostgreSQL before application migrations. CI runs the same critical scan without exclusions.

Trivy 0.76.2 found no critical matches in the local replacement PostgreSQL image or the exact running production image (`sha256:cd405367af24ba1f6b7ff8c01fbd70664584527fb9ea9ef256724ba7b6637b5b`), using the refreshed vulnerability database and no exclusions. The local rebuilt app, Python base and Caddy checks also found none. The earlier Debian image's two critical matches are addressed by the replacement, without suppression. The host uses official stable Docker Engine 29.10.0, Compose 5.8.0, Buildx 0.39.1, containerd 2.4.2 and runc 1.5.3. Its installer is saved as the VM startup script.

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
