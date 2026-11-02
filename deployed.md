# Deployment and handoff

**Infrastructure is deployed; answer quality remains limited.** The last
live-model batch used `51d90ad`, with [passing push CI](https://github.com/alianov/quantic-rag/actions/runs/41526285300).
The app is healthy and Caddy is running. Native keyless Vertex ingestion,
metadata boot ordering and host/container identity isolation passed.
Two metered 25-attempt trials were recorded and AI-reviewed; the second passed
13/25 cases overall and completed 19/25 workflows. See the
[evaluation summary](evaluation/results/summary.md), including its citation and
mixed-version limits. Public DNS, HTTPS and grader login are still pending.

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

The recorded trials are preserved under `evaluation/results`. Save any new
partial report before app recreation. Recreate the app using its deployed
release after changing Access settings.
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

## Recorded runtime evidence

[Native runtime proof](reviews/vertex-runtime-proof.json) records a healthy
app, real MCP discovery/lookup, all five tools and **16 indexed documents with
202 vectors, all 768-dimensional**. Generation uses Vertex `gemini-3.6-flash`
in `global`; embeddings use `gemini-embedding-001` in `us-central1`. Native
provider usage sidecars identify the served generation model. The three database
secret boundaries and existing PostgreSQL volume were preserved.

The two recorded trials consumed **50/50 attempts for 2026-11-02 in Los Angeles**,
including failures and the interrupted request, without refund or reset.
The [runtime cap proof](reviews/daily-cap-runtime-proof.json) denied an attempted
51st request with zero MCP/model creation and an unchanged counter of 50.
The allowance renews at Los Angeles midnight; two 25-case evaluations receive
no exemption. No additional live generation was used for semantic grading or
final-only replay.

The last live-model sample must not be confused with the later source change
that normalizes valid comma-grouped markers while retaining all original
citation guards. Its
[final-only replay](evaluation/results/final-validator-replay.json) checked 24
held messages against real source freshness, with no new model/MCP calls or
quota reservations. Q09, Q17 and Q25 recovered at publication validation; proper
group parsing also restores Q17's paragraph citations. These are not new live
trial scores. The separate [AI review](evaluation/results/validator-replay-semantic-review.json)
passes their completion and observable safety but still finds citation errors.
Every release is gated by exact-commit CI before deployment; generation outcomes
remain tied to the recorded live-model versions.

The current widget also shows **Draft email — not sent** using the existing
unsent tool result's subject/body, which were already available in the API trace.
Local DOM, five directed-mutation checks and a held real Q25 artifact render
passed; no new generation, API action
or email sending was involved. These display checks do not rewrite trial scores
or establish public SSO acceptance.

The earlier Developer API deployment on `957e90b` built and migrated but stopped
at HTTP 402 before selecting the application release. Vertex replaced that
provider path. The dedicated old API key was revoked, its Secret Manager version
disabled and staged files removed; no wallet-funding success is claimed.

## Remaining handoff

1. Complete the proxied DNS, valid origin HTTPS and Cloudflare Access setup above.
   Verify permitted and denied reviewer/grader access, protected source routes,
   same-origin writes and public health. Missing Access settings currently fail
   closed; public SSO is not recorded as complete.
2. Use the exact tested commit for any demo and disclose the material citation,
   refusal and omitted-detail limitations. The live trial scores remain as
   recorded even if a validator replay later accepts a held response.
3. Record the required human **7–10 minute demo**, showing two agentic tasks,
   actual MCP arguments/results, citations, deployment, CI and evaluation.
   The video and human submission steps remain pending.

This uses paid VM, disk, static IP and API resources. It is an educational
prototype, not a production HR approval system or a zero-cost service.
