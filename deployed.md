# Deployment status

Live URL: https://rag-quantic.druim.io/

Deployed `20c798196fd422963bfddd012627bc2c60e7940e` on13 November2026 after [exact-commit CI](https://github.com/alianov/quantic-rag/actions/runs/43486984118) passed. Migration003 and real Vertex ingestion completed before restarting chat;15 Druim policies/73 vectors are active (13US,1CA,1NY), with no old IDs active. App, database and five MCP tools are healthy.

[Fresh live evaluation](evaluation/results/druim-2026-11-13-20c7981/summary.md): 23/25 PASS in independent AI review; Q15 timeout and Q16 missing mandatory clarification remain. Usage 25→49/50, no bypass/reset. Existing Cloudflare Access, TLS, runtime-only DB secrets, keyless Vertex identity and metadata firewall remain in place. Public grader sign-in was not newly exercised; it remains an accepted assumption.

The repository remains private. Rolling back this corpus replacement requires re-ingesting the matching old corpus, not just switching the app image. Deployment retains the database volume and prior image.
