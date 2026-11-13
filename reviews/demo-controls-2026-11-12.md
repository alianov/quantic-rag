# Live demonstration controls — source review

Scoped source review: **PASS**, against base `61be302`. Commit CI and deployed
runtime verification are separate release gates. This review does not rerun or
regrade the existing 25-case model evaluation.

## Accepted behavior

- Two PTO retrieval buttons call the existing MCP search tool with the same
  fixed question and either three or six passages. Results stay side by side,
  use plain text and internal policy links, and make no generated-answer quality
  claim. This retrieval-only operation does not reserve a chat message.
- The selector reads all 25 original evaluation cases. Its public catalog
  contains only case ID, question and employee context, excluding gold answers
  and rubrics. Trusted case binding clears prior server history/results and
  preserves deliberate null and unknown-employee cases. Ordinary manual employee
  selection still accepts only listed employees.
- The chosen question runs through the existing live chat path. Sources and the
  tool trace remain available. A fresh response is explicitly not an automatic
  semantic PASS. Normal generation still uses the shared 50-message daily limit.
- New routes retain Cloudflare identity checks and same-origin checks for
  writes. Case changes are rejected while an answer is running; revision checks
  prevent publication of an answer from an earlier context.

## Verification

The implementation's focused checks passed: 20 web tests, eight authentication
tests, JavaScript syntax and the DOM/control check. All 25 question/context
dispatches were exercised with controlled responses; these are not 25 new live
model evaluations.

An independent report-only reviewer inspected a frozen copy of all source and
tests. Both unchanged mutation controls passed. The existing disposable-copy
matrix method detected every deliberately broken variant:

| Boundary | Detected | Real-gap survivors | Harness errors |
|---|---:|---:|---:|
| Access checks | 5 | 0 | 0 |
| Trusted case binding and independent context | 8 | 0 | 0 |
| Retrieval parameters and generation/quota separation | 6 | 0 | 0 |
| UI dispatch, plain text and retained results | 7 | 0 | 0 |

These are 26 directed known-broken mutations, not an exhaustive mutation score.
No equivalent, cosmetic, cleanup-only or proven-impossible candidates were
excluded. No confirmed feature defect or unjustified new dependency was found.
The review rejected automatic grading and removal of the normal chat cap as
claims this feature does not make. Public grader sign-in and model response
quality are outside these controlled checks.

The repository-native JavaScript consumer, tests and README were synchronized
with the new Quantic routes. Allowly receipt, SDK and cross-repository contracts
are unaffected; their contract-lint lane is not applicable.

A pinned Gitleaks scan of all seven changed implementation/documentation/test
files found zero credentials. The repository remains private. Secret mounts,
Vertex identity, database schema and deployment infrastructure are unchanged.

The owner separately requested one reset of the already-full daily chat meter.
The operator verified 50 before and zero after on 12 November, Los Angeles; the
configured daily limit remains 50. This reset is not credited as an evaluation
pass or a change to the normal usage policy.
