# Deployment status

Live URL: https://rag-quantic.druim.io/

Current app release: `4a01ca128a8b08f5deeb0e05ae4a1c128238d5cd`, deployed on 13 November 2026 after [exact-commit CI](https://github.com/alianov/quantic-rag/actions/runs/43493841468) passed. Health, 15 Druim policies/73 vectors, five MCP tools and runtime source hashes were verified.

[Targeted Q15/Q16 rerun](evaluation/results/druim-q15-q16-2026-11-13-4a01ca1/summary.md): 2/2 PASS in independent AI review. The earlier full 25-case baseline remains 23/25; it was not replaced by the targeted retry. The final two requests used owner-authorized process-only quota overrides, normal reservations first. The public counter stayed 50/50; no public configuration change, reset or refund occurred.

Cloudflare Access, TLS, runtime-only DB credentials, keyless Vertex identity and the metadata firewall remain in place. Public grader sign-in was not newly tested. The repository remains private. Newer uncommitted local-development edits in the other session were left untouched and are not part of this release.

A corpus rollback requires re-ingesting the matching corpus, not only changing the image. The database volume and prior image were retained.
