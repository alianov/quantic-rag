# Quantic RAG

Infrastructure for the Quantic MSAIE fictional-company HR assistant. This first
step starts PostgreSQL with pgvector and provisions restricted database roles.
The application, LangChain agent, MCP tools, policy ingestion, and web login are
not implemented by this infrastructure setup.

The PostgreSQL container settings and role-provisioning pattern are adapted from
Tuttnauer RAG commit `5fb8b40`. There is no Box, file manager, or Keycloak service.
The pgvector image is pinned to the same digest as that working setup.

## Start locally or on the VM

Create an owner-only secrets directory **outside the repository**. Supply three
independent, non-empty, single-line password files named
`postgres_bootstrap_password`, `database_migrator_password`, and
`database_runtime_password`. Do not put secret values in `.env`, Git, command
arguments, or the application container. The directory must be readable by the
Docker daemon; container-mounted files must be readable by their intended users.

```sh
export QUANTIC_SECRET_DIR=/etc/quantic-rag/secrets
python3 scripts/init-secrets.py
docker compose up -d --wait postgres
docker compose run --rm database_bootstrap
docker compose ps
python3 scripts/check-infra.py
python3 scripts/check-database.py
```

The database is `quantic_rag`. It has the `vector` extension and an `app` schema;
application tables will be added by migrations. PostgreSQL has no published port
and uses an internal Docker network. The named `postgres_data` volume preserves
data across container replacement. `docker compose down` retains it; do not use
`--volumes` unless deliberately deleting the database.

The bootstrap job is repeatable, including for existing volumes. Its role and
password updates run in one transaction. Re-run it after changing the migrator
or runtime password files, then recreate the affected consumers. Changing the
bootstrap password file does not rotate an existing database administrator's
password; coordinate that separately. Never delete a volume to rotate passwords.

## Secret boundaries

| Consumer | Permitted secrets |
| --- | --- |
| PostgreSQL | Bootstrap password only |
| One-shot database provisioning | Bootstrap, migrator, and runtime passwords, because it provisions those roles |
| Future migrations | Migrator password only |
| Future application/MCP process | Runtime password and its model-provider API key only |

Each consumer receives named read-only file mounts, never the entire secrets
directory. Host root and the Docker daemon remain trusted. The application must
never receive bootstrap credentials. `quantic_runtime` can use `app` objects and
has ordinary data access to tables created there by `quantic_migrator`, without
schema creation, role administration, or database creation rights.

## Confirmed application direction

- AnythingLLM embedded widget, FastAPI, one LangChain agent, and one FastMCP server
  over stdio in the application container.
- At most eight MCP tool calls per user request; proposed overall timeout is
  60 seconds. These settings are documented in `.env.example` but are not yet
  enforced by application code.
- Gemini 3.6 Flash for generation and tool choice; `gemini-embedding-001` through
  the Gemini Developer API free tier for embeddings.
- Northwind policy documents with attribution, plus fixed synthetic employee
  JSON. No policy documents or employee data have been imported yet.
- PTO and remote-work guidance, with citations, snippets, and operational tool
  traces. Email actions produce drafts only.
- Cloudflare Access with an email allowlist and one-time codes at
  `rag-quantic.druim.io`, backed by a small GCP VM in the FunnelOps project.

The runnable infrastructure check verifies the rendered Compose secret matrix,
closed host ports, internal network, read-only bind mounts, and shell syntax.
It does not establish live SQL grants, cloud connectivity, or application readiness.

## GCP host

The infrastructure target is `quantic-rag` in FunnelOps project
`sturdy-yen-505700-j0`, zone `us-central1-a`: an `e2-small` VM (2 GiB RAM)
with a 20 GB standard persistent boot disk. The disk is retained if the VM is
deleted. This size uses paid GCP resources; the embedding API free tier does
not cover VM, disk, or external-IP costs.

The dedicated `quantic-rag` network permits SSH only from Google's IAP range.
OS Login is enabled, project-wide SSH keys are blocked, and the VM has no
service account. No web or PostgreSQL ports are opened publicly. A public IP
currently provides outbound internet access for installation and image pulls.
The planned hostname and Cloudflare Access are not configured by this step.

```sh
gcloud compute ssh quantic-rag --project=sturdy-yen-505700-j0 \
  --zone=us-central1-a --account=support@funnelops.cv --tunnel-through-iap
```

Docker installation is in `infra/startup.sh`; nonsecret resource settings are
in `infra/gcp.json`. Infrastructure files deploy to `/opt/quantic-rag` and each
secret file is held under the root-only `/etc/quantic-rag/secrets` directory.
Individual files are readable inside their named container mounts; their host
parent directory stays mode `0700`. Host root and Docker remain trusted.

`init-secrets.py` creates random passwords only when a named file is absent.
It never prints values or rotates existing files. On the VM, run these commands
as root (or use `sudo env QUANTIC_SECRET_DIR=...`). `check-database.py` creates
and removes its own uniquely named test table and verifies real runtime login,
vector ranking, schema ownership, and restricted privileges.

## Verified infrastructure

On 1 November 2026, the FunnelOps VM passed Compose isolation checks, real
pgvector cosine retrieval, runtime-password authentication, schema ownership
and restricted-privilege checks. Repeating role provisioning succeeded, and
the database checks still passed after replacing the PostgreSQL container,
confirming the volume retained database roles and the extension. No application
or public chat endpoint is deployed yet.
