# Deployment and handoff

**Q09 and Q17 now pass on deployed `1ea4719`.** Q09 cites both governing device
policies; Q17 gives 42 days versus the 30-day ceiling and the required cited
device/VPN conditions. The [full run](evaluation/results/full-2026-11-12-1ea4719/summary.md)
passes 23/25 in separate AI reviews; Q24/Q25 hit the 60-second deadline.
Their [separate retry](evaluation/results/full-2026-11-12-1ea4719/retry-Q24-Q25/summary.md)
passes 2/2 on identical source in 16.084s/13.874s. All 25 case IDs have passing
current-release results across these attempts, not a clean 25/25 batch.
Both timeouts and all earlier failures remain retained. This is AI review,
not human certification or a guarantee of provider latency.

The source fix passed all 133 exact-commit CI tests before deployment. All 44
checked application files matched before and after each evaluation process.
The later evaluation records and status documents do not change the image.

Streaming sends safe progress followed by the verified answer and Sources.
The tool-call trace stays available. The public limit remains 50 messages per
day. The full `1ea4719` run and its two-case retry used 25 plus two authorized
evaluation-only overrides on 2026-11-12 (Los Angeles). The public counter stayed
50/50; there was no reset, refund or public configuration change. Both operator
processes exited. Diagnostic callbacks retained model identity/token counts
without adding model calls or retaining prompts/credentials. The two timeouts
remain a reliability limitation; their underlying cause was not established.

The repository remains private until the final publication step. The paid-GCP
choice and assumed Cloudflare gate are accepted owner scope decisions; recording
is excluded from this check.

App: https://rag-quantic.druim.io/ · Health: https://rag-quantic.druim.io/health

Cloudflare Access protects both URLs. Owner sign-in was verified through the
public app; grader sign-in and GitHub access still need verification. The owner
configured the two-email policy and proxied DNS. Native origin HTTPS and app
health are verified; certificate-renewal routing remains a separate open check.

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

The user confirmed the **proxied A record** for `rag-quantic.druim.io` pointing to
`34.136.219.140`, and a self-hosted Access app covering the hostname. The
owner-confirmed policy allows exactly `projects@quantic.edu` and
`alianov@gmail.com`. After removing the temporary whole-host Bypass, the root,
`/api/chat`, `/health` and `/static/chat.js` all return 302 redirects to
`druim.cloudflareaccess.com` with the configured audience;
the two-email policy has not been independently read back through the API.

The optional Caddy edge retains native automatic HTTPS. With the whole-host
Access Bypass temporarily enabled, Caddy obtained a production Let's Encrypt
certificate using HTTP-01 validation. Native origin TLS 1.3 passed standard-root
and hostname verification for `rag-quantic.druim.io`; the issuer is Let's Encrypt
YE1. It expires **2027-02-01 01:12:15 UTC** (**2027-01-31 17:12:15 PST**).
During certificate issuance, public HTTPS `/health` returned 200 with the database,
MCP, 16 indexed documents and all five tools available; the anonymous public root
returned 401 from the app. With Access restored, both now redirect to login.
No Origin CA certificate or additional secret mount is deployed. See the
[sanitized runtime proof](reviews/cloudflare-access-runtime-proof.json).

The owner configured a second self-hosted Access app for the certificate-challenge
path with **Bypass Everyone**, removed Bypass from the main hostname app, and
confirmed Cloudflare SSL/TLS **Full (strict)** mode. Protected routes pass the
login-redirect check, but renewal routing does not: an HTTP probe of
`/.well-known/acme-challenge/quantic-final-probe` returns 301 to HTTPS, then the
HTTPS path returns 302 to Access. The narrow app's routing needs correction and
another probe before unattended renewal can be claimed. The allowlist and SSL
mode are owner-confirmed; neither has been independently read back through the API.

The following **nonsecret** settings are configured in root-owned
`/etc/quantic-rag/app.env` on the VM:

```dotenv
APP_ENV=production
PUBLIC_ORIGIN=https://rag-quantic.druim.io
CF_ACCESS_TEAM_DOMAIN=druim.cloudflareaccess.com
CF_ACCESS_AUD=da2c0505a9a0e0eb065c4471f4dc4d6901554c797e1efa4e7576ae7932c3a114
```

The recorded trials are preserved under `evaluation/results`. Save any new
partial report before app recreation. Recreate the app using its deployed
release after changing Access settings.
The app can fetch the configured team's two signing keys. Missing or invalid Access
tokens now return 401, and the internal `/health` check passes. Public chat and
policy access require a valid signed Access JWT. The app checks issuer, audience,
signature and expiry; those app checks also held during the temporary edge Bypass.
Never enable local mode on the VM to bypass this handoff. `/health` checks
database/MCP/index availability without calling the generation model.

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

1. Correct and verify the narrow certificate-renewal Bypass routing above.
   Verify permitted and denied reviewer/grader access, protected source routes,
   same-origin writes and public health. Public SSO is not recorded as complete;
   the owner confirmed DNS and the two-email Access policy.
2. Use the exact tested commit for any demo and disclose the material citation,
   refusal and omitted-detail limitations. The live trial scores remain as
   recorded even if a validator replay later accepts a held response.
3. Record the required human **7–10 minute demo**, showing two agentic tasks,
   actual MCP arguments/results, citations, deployment, CI and evaluation.
   The video and human submission steps remain pending.

This uses paid VM, disk, static IP and API resources. It is an educational
prototype, not a production HR approval system or a zero-cost service.
