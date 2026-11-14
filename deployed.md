# Deployment status

Live URL: https://rag-quantic.druim.io/

Current app release: `0af611fadeb68826b497e5fcde6864b73928e472`, deployed on 13 November 2026 after [exact-commit CI](https://github.com/alianov/quantic-rag/actions/runs/43555141043) passed. Health, 15 Druim policies, five MCP tools, runtime source hashes, private environment settings, the metadata firewall and origin HTTPS were verified. Public HTTPS redirects to Cloudflare Access sign-in as expected. The rollout briefly stopped the app for migration and ingestion; it is now healthy. Model answer-quality evaluations below were not rerun for this deployment.

[Targeted Q15/Q16 rerun](evaluation/results/druim-q15-q16-2026-11-13-4a01ca1/summary.md): 2/2 PASS in independent AI review. The earlier full 25-case baseline remains 23/25; it was not replaced by the targeted retry. The final two requests used owner-authorized process-only quota overrides, normal reservations first. The public counter stayed 50/50; no public configuration change, reset or refund occurred.

Cloudflare Access, TLS, runtime-only DB credentials, keyless Vertex identity and the metadata firewall remain in place. Public grader sign-in was not newly tested. The repository remains private. Older local-only work is preserved on `codex/local-before-history-sync-20261113`.

A corpus rollback requires re-ingesting the matching corpus, not only changing the image. The database volume and prior image were retained.
