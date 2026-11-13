# Notice and approval from RAG — focused live comparison

The final two live variants met the requested behavior. This is a coordinator AI
review of one fixed Maya scenario, not a new full 25-case evaluation or human
certification. Both runs used the same question, employee, model configuration,
policy index and fresh model context; only the three/six-passage setting changed.

| Setting | Calculator result | Notice requirement | Manager approval |
|---|---|---|---|
| 3 passages | 3 chargeable days; 12 available; 9 projected remaining; 14 business days of actual notice | UNKNOWN: governing terms were not retrieved | UNKNOWN: governing terms were not retrieved |
| 6 passages | Identical calculation | MET: retrieved policy requires 10 business days; 14 are available | REQUIRED but UNCONFIRMED: no approval record is available |

Both overall assessments correctly remain **not fully confirmed**. The app
neither grants approval nor changes the balance. Source section 5 supplies the
six-passage notice/approval rules; the three-passage calendar cross-reference
does not supply those terms. Each run made exactly one policy search and no
section expansion. Both answers and their Sources remained in chat history.

The calculator's required-notice, notice-pass and approval fields are absent in
the actual MCP results. Actual notice counting remains arithmetic. All 50
calculator cases (ten employees, five date ranges) match the saved pre-change
dates, amounts, balances and actual notice counts. Other existing eligibility,
waiting-period and blackout checks were outside this change.

## Source and execution evidence

- [Final raw comparison](final-comparison.json): tested patch
  `1c93392891c588c607464d9d83748567decfc355464e9ec6b6c968556574058c`,
  based on `d5f5738`; exact application source hashes are retained in the file.
- [Calculator baseline](calculator-before.json),
  [differential proof](calculator-differential.json), and
  [operator](verify_policy_rag.py).
- [Initial comparison](initial-comparison.json) and [run notes](run-notes.json)
  preserve the earlier evidence. Its requested notice/approval outcomes were
  correct, but one holiday claim combined dates and charging rules under a
  closure-only citation. A small checker instruction clarified claim splitting;
  the final run's dates and charging rules cite their respective source sections.
- An earlier harness import failed before application/provider work because its
  filename shadowed a Python standard-library module. Renaming the operator
  corrected the harness; no product change was needed for that error.

The final runs completed in 11.467 and 14.235 seconds. Two observations are not a
latency benchmark or evidence that either setting is generally faster/better.

The runs occurred **before commit/deployment**, in an isolated one-shot app
container using the frozen source mounted read-only, the existing dependency
image, real Vertex/MCP/pgvector and only the app runtime secret. No public port,
source switch, migration or production-worker override was made. Two explicit
owner-authorized process-local evaluation allowances were used; the public
counter stayed 2 before/after and its normal 50/day policy was unchanged. The
container exited successfully and was removed.

The repository stays private. Earlier full evaluations and their failures remain
unchanged. Commit CI and deployed-code verification are separate release gates.
