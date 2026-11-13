# Deployment status

The Druim handbook replacement is a working-tree change. It has not been
deployed. No old runtime proof or old-corpus evaluation score is evidence for
this release. The configured service URL is https://rag-quantic.druim.io/.

After committing the reviewed change and passing CI on that exact revision,
use the existing scripts/deploy.py workflow with the configured operator account.
Deployment must apply migration 003 and ingest all 15 replacement sources before
serving new answers. Pause traffic during corpus replacement: indexing is atomic
per document, not across the corpus. Ingestion deletes indexed sources absent
from the new corpus only after all replacements succeed. Re-ingest the matching
corpus if rolling back; changing only the app image does not restore old sources.

The existing Cloudflare Access, TLS, keyless Vertex ADC, restricted database
roles, metadata firewall, shared daily allowance and draft-only tool boundaries
still apply. Verify health, 15 active documents, absence of old policy IDs and
correct CA/NY retrieval against the deployed version. Run fresh evaluations and
record actual results before claiming release quality. No quota bypass is part
of this change.
