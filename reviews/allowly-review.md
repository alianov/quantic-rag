Current Vertex and usage review: [vertex-and-usage-review.md](vertex-and-usage-review.md).

# Historical initial implementation review

**Overall: INCOMPLETE. Scoped local implementation gates: PASS.**
Live Gemini ingestion/workflows/evaluation remain blocked by a prepaid-wallet
HTTP 402. Public DNS and Cloudflare Access are the agreed user handoff; public
HTTPS and permitted/denied login have not been accepted yet.

## Reviewed state and scope

Base: `e1e06d4`. Final source snapshot SHA-256:
`857a5bc9f8be7a2ce042be6eaacc0867922fa435d81fd813c85cd1e345c50b75`.
The source manifest records all 71 files in that snapshot. These review artifacts
were added afterward; runtime source and tests were rechecked unchanged.
Later documentation and billing metadata updates record actual cloud results.

Reviewed against the agreed Docker/PGvector reuse, AnythingLLM widget, five real
MCP tools, bounded LangChain loop, fixed Northwind data, two workflows, private
repository, small FunnelOps VM, per-consumer secret mounts and Cloudflare Access.
Ponytail, self-refinement, contract classification, mutation QA and independent
inverse review were applied. Two correction rounds were used.

## Corrections

- Carry PDF headings across physical pages, including headings at page ends;
  preserve page-specific chunks and bump the ingestion profile to v2.
- Normalize embeddings without overflowing/underflowing on extreme finite values.
- Count unavailable, timeout and limit outcomes as failed evaluation attempts.
- Keep the widget inside its page so employee controls and evidence remain usable.
- Strengthen missing-claim, citation, date/calendar, employee, output-shape and
  tool-budget tests. Added regressions pass on the corrected snapshot and fail
  the corresponding known broken version/mutant in disposable copies.

## Verification

- `python -m unittest discover -s tests -v`: 62 passed, with a disposable real
  PostgreSQL/pgvector database and real MCP stdio discovery/invocation. Answer
  models were deterministic test doubles; this is not a live-model score.
- Compose secret/network/port checks, shell syntax, JavaScript syntax, corpus
  parsing and recorder self-check passed. No credential payloads were found in
  repository files by the focused Google-key/private-key scan.
- Docker image built. It parsed all 16 documents as a nonroot user on a read-only
  filesystem. With only the runtime password mounted it reached the disposable
  DB and discovered all five MCP tools. The empty index correctly reported
  unavailable, rather than claiming healthy retrieval.
- Browser verification found and fixed the widget layout. Employee controls and
  evidence remain visible; the PTO button reached the backend and displayed the
  expected operational failure while provider credentials/quota were unavailable.
- Scoped mutation QA: 439 generated mutants, 401 killed, zero real survivors,
  three equivalent and 35 cosmetic exclusions. Each distinct scored boundary
  reached 100% for this generated set. See `mutation-scores.json` and
  `mutation-proof.json`; this does not establish detection of every possible bug.

The QA lane was report-only, used disposable mutation copies and reused prior
kills only when the scoped function and dependencies were unchanged. Publication
checks exercised idempotency, rollback and active-version retrieval against SQL.
Concurrent advisory-lock removal was not generated as a mutation.

## Claims and limits

Independent inverse review retained the PDF-section and evaluation-total defects;
both were reproduced and corrected. No authentication bypass or real sending/
approval capability was found. Signed Access identity, selected-employee tool
binding, the shared eight-execution counter, transactional publication and
citation identity/freshness survived the scoped review. This is evidence for
those paths, not proof of real-model groundedness or production readiness.

The 60-second operation timeout cancels provider/tool work. MCP subprocess
cleanup can add a short delay; tiny-timeout probes did not establish a material
breach at the production setting. Finance/Sales and unusual file-input states
were retained as reachable or unproven, rather than deleted as impossible.

No removable dependency or redundant external load was justified. No Allowly
public API, SDK, receipt, decision contract or consumer was changed; the
Allowly cross-repository contract/linter lane is therefore not applicable.

## Deployment and remaining evidence

GitHub CI tests/builds. The operator deployment checks successful push CI for the
exact commit before uploading committed source through IAP. Automatic approval
review rejected a persistent CI VM-admin grant; that grant was not installed.
Unused CI identities and the unused model-only identity/role were removed.
Google's service-account key restriction was left in place.

After usable model billing, ingest the 16 sources, run both real workflows and the
25 fixed evaluation cases, review their semantic metrics and run the retrieval
comparison. Save the actual served model, tested commit and measured latency.
After the user completes DNS and Access, verify HTTPS and allowed/denied access.
The human-recorded demonstration remains a submission step; see `demo.md`.

Push CI for `957e90be1d63c0c75e38466df526652e10a98c70` passed:
https://github.com/alianov/quantic-rag/actions/runs/41399170699.
The VM built its image and completed migrations; ingestion failed with HTTP 402.
The API project now uses Druim Pacific LLC 1 billing. No app release was accepted.
