# Local verification - 2026-11-13

This report covers the replacement Druim handbook. It contains no inherited
student-corpus scores and no live model-quality measurement.

- Full suite after the Druim rename: 156 tests passed against an isolated PostgreSQL/pgvector database,
  with migrations, restricted runtime/migrator roles and real MCP stdio enabled.
- Real SQL checks verified CA search excludes NY, NY excludes CA, US core-only
  search excludes both supplements, and section lookup cannot cross state scope.
- A separate publication check ingested all 15 replacement documents with fixed
  test vectors, verified deletion of an absent synthetic source and its chunks,
  and checked US/CA/NY query boundaries. No model or production database was used.
- Ingestion parser: all 15 new IDs, explicit jurisdictions, 73 nonempty chunks and
  four formats checked. Both one-page PDFs were rendered and visually inspected.
- Chat JavaScript syntax/DOM checks, recorder self-check, rendered Compose secret
  and network boundaries, and shell syntax checks passed.

Corpus inventory SHA-256: 2cc7db6100c6ef4f67598c2ca4aa168b4e213bf131d91408722d9b3faf3a670e

Case-file SHA-256: 4596a61098929d5d681447e1304185892393f5db39e1b98afa836286b5b4a728

Gold answers are new expectations defined from the replacement policies. These
checks do not prove that a live model will answer all 25 tasks correctly. Fresh live quality, latency and deployed proof now appear in [the new baseline](results/druim-2026-11-13-20c7981/summary.md): 23/25 PASS in independent AI review.
The offline checks used no live quota. The subsequent live batch used 24 normal reservations, 25→49/50, no bypass. This change was subsequently deployed as 20c7981.

The historical reviews/ archive was removed at the owner's request. No old review
results are carried into this verification or the new evaluation.

Druim branding, policy IDs and fictional contacts were checked across source text,
all 15 policies and 25 cases. Both PDF text and rendered pages were verified.
The Clef CC0 license bytes and source links are unchanged. Employee and holiday
fixtures retain their original values. The corpus inventory hash above uses
compact sorted JSON mapping corpus-relative paths to their SHA-256 digests.
