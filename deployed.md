# Deployment status

**Live application deployment and acceptance have not passed.** Operator-authenticated
Vertex requests succeeded for `gemini-embedding-001` (768 dimensions,
`us-central1`) and `gemini-3.6-flash` (`global`). The older Developer API prepaid
wallet failure is recorded below as history; it no longer describes the selected
provider path. VM identity attachment, container metadata isolation, VM-ADC
ingestion, model workflows and evaluation remain pending. No live quality or
latency scores are available.

| Resource | Current setting |
| --- | --- |
| Intended URL | https://rag-quantic.druim.io |
| VM project | `sturdy-yen-505700-j0` (FunnelOps) |
| VM | `quantic-rag`, `us-central1-a`, `e2-small`, 2 GiB RAM |
| Retained disk | 20 GB `pd-standard`; existing PostgreSQL volume preserved |
| Static address | `quantic-rag-origin`: `34.136.219.140` |
| Ingress | SSH through IAP; web firewall allows Cloudflare IP ranges only |
| VM service account | `quantic-rag-vertex@sturdy-yen-505700-j0.iam.gserviceaccount.com`, created; attachment pending |
| Vertex API project | `funnelops-quantic-ai-20261101`, linked to Druim Pacific LLC 1 billing |
| Model credentials | Planned keyless ADC from VM metadata; no API-key or service-account-key mount |
| API-project role | `quanticVertexCaller`: `aiplatform.endpoints.predict`, `serviceusage.services.use` only |
| Model identity network | App/ingest-only `model_egress`, host bridge `br-quantic-ai` |

## DNS and Cloudflare Access handoff

The user will create a **proxied A record** for `rag-quantic.druim.io` pointing to
`34.136.219.140`. The optional Caddy edge serves the origin over HTTPS after DNS
and certificate validation succeed. Use Cloudflare SSL/TLS **Full (strict)** once
the valid origin certificate is issued. A certificate attempt or a DNS record
alone does not establish a working application.

Let Caddy finish certificate issuance before enabling Access. Otherwise Access
can intercept the ACME HTTP challenge. Protected app routes stay closed while
the Access settings are missing.

In Cloudflare Zero Trust, create a self-hosted Access application covering the
entire hostname, including `/api`. Enable email one-time codes and allow only
the intended reviewer emails, including the grader. Add these **nonsecret**
settings to root-owned `/etc/quantic-rag/app.env` on the VM:

```dotenv
APP_ENV=production
PUBLIC_ORIGIN=https://rag-quantic.druim.io
CF_ACCESS_TEAM_DOMAIN=YOUR-TEAM.cloudflareaccess.com
CF_ACCESS_AUD=YOUR-APPLICATION-AUDIENCE
```

Recreate the app container using its deployed release after changing settings.
Public chat and policy access remain blocked until Access is configured and a
valid signed JWT is presented. The app checks issuer, audience, signature and
expiry. Never enable local mode on the VM to bypass this handoff. `/health`
checks database/MCP/index availability without calling the generation model.

## Operator deployment after green CI

Commit and push the reviewed source, then wait for the latest push CI run for
that exact commit to pass. CI only tests and builds; it has no VM administrator
role. From a clean checkout, the authorized operator runs:

```sh
python3 scripts/deploy.py --account=support@funnelops.cv --edge
```

The script verifies the exact-commit CI result, uploads committed source through
IAP, builds a versioned image, applies migrations, ingests changed documents and
waits for app health. It selects the new release only after success and retains
the previous app image for rollback. PostgreSQL data is retained. It never
uploads local environment files, secret directories or GitHub credentials.

The three database password files remain in `/etc/quantic-rag/secrets`; their
consumer boundaries are unchanged. App and ingestion receive only the runtime
database password. Model credentials come from VM metadata ADC, not a provider
key file or downloaded service-account key. Existing database roles and volumes
must be preserved.

The native `quantic-metadata-firewall.service` is required before Docker starts.
Only the app/ingest `br-quantic-ai` bridge may access metadata identity endpoints.
Other container bridges retain TCP/UDP port 53 access to the metadata address for
DNS; metadata token access is denied. The app/edge proxy and database networks
are internal, while the edge has its own egress bridge. Host root and Docker
administrators remain trusted. These rules require live VM verification; static
Compose checks do not prove runtime isolation.

## Remaining acceptance evidence

Attach the scoped VM account and verify both permitted app/ingest metadata ADC
and denied metadata token access from other containers, including after Docker
restart. Run ingestion and the two real-model workflows, then record the tested
commit, actual model served and evaluation results. After the
user completes DNS and Access, verify HTTPS, permitted login, denied login,
same-origin writes, source access and public health. Append observed results
here; do not treat the offline suite or initial database checks as live app
acceptance. This deployment uses paid VM, disk, static IP and API resources;
no free-tier capacity or zero-cost operation is promised.

## Historical Developer API deployment attempt — 2 November 2026 UTC

Commit `957e90be1d63c0c75e38466df526652e10a98c70` passed
[push CI](https://github.com/alianov/quantic-rag/actions/runs/41399170699), including
real database/MCP tests and the Linux image build. Its source was uploaded to
`/opt/quantic-rag/releases/957e90be1d63c0c75e38466df526652e10a98c70`.
The image built on the VM and migrations completed. Ingestion then failed with
HTTP 402, so app/edge startup and the current-release switch did not run.
The deployment is prepared but is not an accepted running chat service.

That attempt used the previous Developer API key path. After the API project
was moved to Druim Pacific LLC 1, direct retries and the VM ingestion retry still
reported depleted prepaid credit. The temporary billing-link permission was
removed. No successful model run or application release is attributed to that
attempt.

## Observed Vertex operator proof; VM runtime pending

The selected provider is now Vertex in API project
`funnelops-quantic-ai-20261101`, billed to Druim Pacific LLC 1. Operator-authenticated
requests succeeded for both the 768-dimensional embedding model in `us-central1`
and generation model in `global`. This resolves model availability for that
operator path, rather than proving the earlier wallet was funded.

The FunnelOps VM service account has been created with the two-permission custom
role on the API project and no service-account keys. It is not attached to the VM
yet. The repository now uses metadata ADC and the host-native network guard;
account attachment, firewall behavior, VM-ADC ingestion, public deployment and
evaluation must still be observed before they can be marked passed.
