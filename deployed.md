# Deployment status

The implementation is ready for review and CI. **Live application deployment and
acceptance have not passed.** The latest embedding attempt returned HTTP 402
because Google's prepaid wallet needs funding. The user has been asked to fund
it. Live ingestion, model workflows and evaluation must be retried afterward;
no live quality or latency scores are available.

| Resource | Current setting |
| --- | --- |
| Intended URL | https://rag-quantic.druim.io |
| VM project | `sturdy-yen-505700-j0` (FunnelOps) |
| VM | `quantic-rag`, `us-central1-a`, `e2-small`, 2 GiB RAM |
| Retained disk | 20 GB `pd-standard`; existing PostgreSQL volume preserved |
| Static address | `quantic-rag-origin`: `34.136.219.140` |
| Ingress | SSH through IAP; web firewall allows Cloudflare IP ranges only |
| VM service account | None |
| Gemini API project | `funnelops-quantic-ai-20261101`, linked to Druim Pacific LLC 1 billing |
| Gemini key | Secret Manager `quantic-rag-gemini-api-key`; VM named file mounted only by app/ingest |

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

The provider key's VM path is `/etc/quantic-rag/secrets/gemini_api_key`; the three
database password files stay in the same owner-only directory. Each consumer
gets only its named files; see [README.md](README.md). The VM has no automatic
Secret Manager access. Existing database roles and volumes must be preserved.

## Remaining acceptance evidence

After wallet funding, rerun ingestion and the two real-model workflows, then
record the tested commit, actual model served and evaluation results. After the
user completes DNS and Access, verify HTTPS, permitted login, denied login,
same-origin writes, source access and public health. Append observed results
here; do not treat the offline suite or initial database checks as live app
acceptance. This deployment uses paid VM, disk, static IP and API resources;
no free-tier capacity or zero-cost operation is promised.

## Observed deployment attempt — 2 November 2026 UTC

Commit `957e90be1d63c0c75e38466df526652e10a98c70` passed
[push CI](https://github.com/alianov/quantic-rag/actions/runs/41399170699), including
real database/MCP tests and the Linux image build. Its source was uploaded to
`/opt/quantic-rag/releases/957e90be1d63c0c75e38466df526652e10a98c70`.
The image built on the VM and migrations completed. Ingestion then failed with
HTTP 402, so app/edge startup and the current-release switch did not run.
The deployment is prepared but is not an accepted running chat service.

The API project was moved to Druim Pacific LLC 1, as approved. The temporary
billing-link permission was removed. Direct embedding and generation retries,
and the VM ingestion retry, still reported depleted prepaid credit. Add Gemini
credit at https://aistudio.google.com/billing under the Druim billing account.
Do not send the API key in chat. The existing file mounts remain unchanged.
