# Deployment status

Live URL: https://rag-quantic.druim.io/

Current app release: `b6099dc1520c18a1b21e4cf4030bb3b38a57bc05`, deployed on 20 November 2026 after [exact-commit CI](https://github.com/alianov/quantic-rag/actions/runs/44816848022) passed. The existing VM in `sturdy-yen-505700-j0` now uses Docker's official stable APT packages: Docker Engine 29.10.0, Compose 5.8.0, Buildx 0.39.1, containerd 2.4.2 and runc 1.5.3. The corrected installer is saved as the VM startup script. No VM migration or DNS change was performed.

The pinned images provide PostgreSQL 15.20/pgvector 0.8.7 and Caddy 2.11.9. The app image was rebuilt without cached layers and uses Python 3.13.18 and Gemini 3.8 Flash with `LOW` thinking. Origin HTTPS, database and MCP health, 15 policies, 73 chunks and the metadata firewall were verified. Policy and chunk hashes and database volume identity matched the pre-upgrade records; usage totals were preserved. The validated root-only database backup is `/opt/quantic-rag/backups/20261120-before-engine-9d07872/database.dump` (mode 600). The same root-only directory retains the pre-upgrade database hashes, volume metadata and available Docker/containerd configuration.

A normal-allowance live Q01 answer returned the expected 20-day annual vacation benefit, no tenure tiers and the PTO policy citation in 14.56 seconds. The full 25-case evaluation was not rerun. A fresh scan recognized all 100 deployed Python packages and found no critical scanner matches. The two upstream PostgreSQL image matches documented in README remain unresolved.

Keep the upgraded database image when rolling back app code; a database downgrade requires a matching backup because the vector extension was upgraded.

[Targeted Q15/Q16 rerun](evaluation/results/druim-q15-q16-2026-11-13-4a01ca1/summary.md): 2/2 PASS in independent AI review. The earlier full 25-case baseline remains 23/25; it was not replaced by the targeted retry. The final two requests used owner-authorized process-only quota overrides, normal reservations first. The public counter stayed 50/50; no public configuration change, reset or refund occurred.

Cloudflare Access, TLS, runtime-only DB credentials, keyless Vertex identity and the metadata firewall remain in place. Public grader sign-in was not newly tested. The repository remains private. Older local-only work is preserved on `codex/local-before-history-sync-20261113`.

A corpus rollback requires re-ingesting the matching corpus, not only changing the image. The database volume and prior image were retained.
