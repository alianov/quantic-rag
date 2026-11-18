# Deployment status

Live URL: https://rag-quantic.druim.io/

Current app release: `dfb104cc7b66395954750e977f48c2aff83eeb8a`, deployed on 17 November 2026 after [exact-commit CI](https://github.com/alianov/quantic-rag/actions/runs/44231077757) passed. The existing VM in `sturdy-yen-505700-j0` was restarted after billing was restored. Gemini 3.8 Flash uses the supported `LOW` thinking level; live tool-call and structured-output checks passed. Origin HTTPS, database health, 15 indexed policies, five MCP tools, the metadata firewall and the deployed agent source hash were verified. A live Q01 policy answer matched the expected flat 20-day annual vacation benefit and no tenure tiers, using the normal daily allowance. The full answer-quality evaluation was not rerun. The PostgreSQL volume and previous app image were retained. No disk migration or DNS change was performed; unused migration resources created during preparation were removed.

[Targeted Q15/Q16 rerun](evaluation/results/druim-q15-q16-2026-11-13-4a01ca1/summary.md): 2/2 PASS in independent AI review. The earlier full 25-case baseline remains 23/25; it was not replaced by the targeted retry. The final two requests used owner-authorized process-only quota overrides, normal reservations first. The public counter stayed 50/50; no public configuration change, reset or refund occurred.

Cloudflare Access, TLS, runtime-only DB credentials, keyless Vertex identity and the metadata firewall remain in place. Public grader sign-in was not newly tested. The repository remains private. Older local-only work is preserved on `codex/local-before-history-sync-20261113`.

A corpus rollback requires re-ingesting the matching corpus, not only changing the image. The database volume and prior image were retained.
