# Deployment status

**Infrastructure deployment passed; generation and public acceptance remain open.**
Release `5ff0d8e` passed [push CI](https://github.com/alianov/quantic-rag/actions/runs/41521078779)
and is the current VM release. The app is healthy, Caddy is running, and native
Vertex ADC ingestion published 16 documents and 202 vectors of 768 dimensions.
Boot ordering and host/container metadata isolation passed. The first two
generation evaluation cases then failed before tool execution; the run paused
during Q03. Public DNS/Access handoff and successful model workflows are still
pending. No live answer-quality or representative latency scores are claimed.

| Resource | Current setting |
| --- | --- |
| Intended URL | https://rag-quantic.druim.io |
| VM project | `sturdy-yen-505700-j0` (FunnelOps) |
| VM | `quantic-rag`, `us-central1-a`, `e2-small`, 2 GiB RAM |
| Retained disk | 20 GB `pd-standard`; existing PostgreSQL volume preserved |
| Static address | `quantic-rag-origin`: `34.136.219.140` |
| Ingress | SSH through IAP; web firewall allows Cloudflare IP ranges only |
| VM service account | `quantic-rag-vertex@sturdy-yen-505700-j0.iam.gserviceaccount.com`, attached with `cloud-platform` OAuth scope |
| Vertex API project | `funnelops-quantic-ai-20261101`, linked to Druim Pacific LLC 1 billing |
| Model credentials | Keyless ADC from VM metadata; native ingestion verified; no API-key or service-account-key mount |
| API-project role | `quanticVertexCaller`: `aiplatform.endpoints.predict`, `serviceusage.services.use` only |
| Model identity network | App/ingest-only `model_egress`, host bridge `br-quantic-ai`; runtime isolation verified |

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

Preserve the existing partial evaluation report from the app container's `/tmp`
before any app recreation. Recreate the app using its deployed release after
changing settings.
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

The native `quantic-metadata-firewall.service` is required before network, DNS and
Docker services start.
Only the app/ingest `br-quantic-ai` bridge may access metadata identity endpoints.
Other container bridges retain TCP/UDP port 53 access to the metadata address for
DNS; metadata token access is denied. The app/edge proxy and database networks
are internal, while the edge has its own egress bridge. Host root and Docker
administrators remain trusted. Native boot evidence verified the guard started
before its consumers; nonroot host metadata access was denied while root identity,
DNS and PostgreSQL remained available. Container checks allowed the app/model
bridge and denied metadata access from edge, proxy and database networks; edge
DNS still worked. The app ran as `10001:10001`, dropped all capabilities and
mounted only its runtime database password. Missing Access settings returned 503.

## Remaining acceptance evidence

Diagnose the generation failures after operator CLI reauthentication, then run
the two real-model workflows and complete the metered evaluations. Record the
tested commit, actual model served and reviewed results. After the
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
At that point the new application release was not selected.

That attempt used the previous Developer API key path. After the API project
was moved to Druim Pacific LLC 1, direct retries and the VM ingestion retry still
reported depleted prepaid credit. The temporary billing-link permission was
removed. No successful model run or application release is attributed to that
attempt.

## Observed Vertex operator proof and native deployment

The selected provider is now Vertex in API project
`funnelops-quantic-ai-20261101`, billed to Druim Pacific LLC 1. Operator-authenticated
requests succeeded for both the 768-dimensional embedding model in `us-central1`
and generation model in `global`. This resolves model availability for that
operator path, rather than proving the earlier wallet was funded.

The FunnelOps VM service account is now attached with the two-permission custom
role on the API project and no service-account keys. Native boot and container
acceptance passed, and VM-metadata ADC ingestion completed for all 16 documents.
The index contains 202 vectors, all 768-dimensional; `/health` reported database,
MCP and index availability with all five tools. This health result does not call
or validate the generation model. The old dedicated API key was revoked, its
Secret Manager version disabled, and staged key files removed.

[Captured runtime evidence](reviews/vertex-runtime-proof.json) records the native
boot and container acceptance results; it does not establish generation quality.

## Generation evaluation checkpoint — 2 November 2026

Q01 failed before tool execution with generic `ExceptionGroup` after **26.494 s**;
Q02 failed the same way after **59.647 s**. The run paused during Q03, without a
confirmed completed outcome for that case. The observed shared daily counter
was **3**; failed or interrupted reserved attempts were not refunded or reset.
These two failure durations are not successful-answer latency or a representative
p50/p95 sample. No groundedness, citation-accuracy or workflow score is available.

All users and operator trials share **50 real AI chat attempts per Los Angeles
calendar day**. The two authorized 25-case trials use the normal metered path,
with no exemption; failures and diagnostics also consume reserved attempts.
At this checkpoint operator diagnostics awaited CLI reauthentication and Q04 had
not run. Do not infer a root cause for the generic exception or
attribute the operator CLI expiry to a proven VM-metadata credential failure.
