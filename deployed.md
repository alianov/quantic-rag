# Deployment status

Live URL: https://rag-quantic.druim.io/

Current app release: `d20dc71bd5999cf0a6f641df297b57f9f274baae`, deployed on 20 November 2026 after [exact-commit CI](https://github.com/alianov/quantic-rag/actions/runs/44821313377) passed. The existing VM in `sturdy-yen-505700-j0` uses official stable Docker Engine 29.10.0, Compose 5.8.0, Buildx 0.39.1, containerd 2.4.2 and runc 1.5.3. No VM migration or DNS change was performed.

Both reported PostgreSQL image findings are addressed. `CVE-2026-6653` is removed by replacing Debian's older XML parser with Alpine libxml2 `2.13.9-r2`, which includes the upstream fix. The Go binary associated with `CVE-2025-68121` is removed; the official entrypoint and initialization helper now use native `su-exec`. PostgreSQL remains 15.20 and pgvector remains 0.8.7. Trivy 0.76.2 scanned the exact running image ID `sha256:cd405367af24ba1f6b7ff8c01fbd70664584527fb9ea9ef256724ba7b6637b5b` with its refreshed database: zero critical findings, no Go binaries, no exclusions. Root-only scan and live verification records are saved beside the database backup.

The Debian cluster was logically restored into the separate `quantic-rag_postgres_alpine_data` volume before selecting it in the production environment. Every app table matched its pre-cutover row count and content hash: 15 policies, 73 chunks and eight historical usage records. Sequence values, owners, permissions, database settings and roles were verified during restore; owners, permissions and sequences were checked again after deployment. The original `quantic-rag_postgres_data` volume is retained. The validated root-only backup directory is `/opt/quantic-rag/backups/20261120-before-postgres-alpine` (mode 700), containing `database.dump`, `roles.sql`, before/after records and the previous environment (mode 600). The local database was also restored and verified before its image switch.

All 171 Python tests passed against the restored database, along with infrastructure checks and browser checks. The public upstream XML reproducer crashed the original Debian image with AddressSanitizer. Both the original and minimized XML inputs completed successfully in the fixed native image. The fixed Alpine harness ran without AddressSanitizer because that compiler runtime was unavailable; the fixed package version, native reproducer, XML query controls and final image scan provide the verification evidence. CI independently passed initialization, native privilege-drop checks, the critical scan, real database tests, firewall checks and the app build.

Origin HTTPS, database and MCP health, all five tools, the metadata firewall and a real vector distance query passed after rollout. A normal-allowance live Q01 answer returned the expected 20-day annual vacation benefit, no tenure tiers and the PTO policy citation in 24.78 seconds. The full 25-case evaluation was not rerun. The app image was rebuilt without cached layers and uses Python 3.13.18, Gemini 3.8 Flash with `LOW` thinking and Caddy 2.11.9.

Keep the new database image and volume for app-only rollback. Switching back to the retained Debian volume after new writes would lose those later writes; recovery must account for them. A corpus rollback also requires re-ingesting the matching corpus.

[Targeted Q15/Q16 rerun](evaluation/results/druim-q15-q16-2026-11-13-4a01ca1/summary.md): 2/2 PASS in independent AI review. The earlier full 25-case baseline remains 23/25; it was not replaced by the targeted retry. The final two requests used owner-authorized process-only quota overrides, normal reservations first. The public counter stayed 50/50; no public configuration change, reset or refund occurred.

Cloudflare Access, TLS, runtime-only DB credentials, keyless Vertex identity and the metadata firewall remain in place. Public grader sign-in was not newly tested. The repository remains private. Older local-only work is preserved on `codex/local-before-history-sync-20261113`.

A corpus rollback requires re-ingesting the matching corpus, not only changing the image. The database volume and prior image were retained.
