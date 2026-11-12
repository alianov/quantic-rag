# Full 25-case evaluation on `1ea4719` — 12 November 2026

**Full batch: 23/25 PASS. Separate Q24/Q25 retry: 2/2 PASS on identical source.** All 25 case IDs have passing current-release results across these attempts, not a clean 25/25 batch. Both timeout failures remain FAIL. No successful record replaces a failed record. These are separate AI reviews, not human certification or an official grade.

Q09 now retrieves/cites both governing personal-device restrictions. Q17 now calculates 42 inclusive days, compares the 30-day ceiling, names advance People Operations/Legal approval and cites the required company-device/VPN conditions. The two originally requested fixes pass.

| Case | Full batch | Separate retry | Finding |
|---|---|---|---|
| Q01 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q02 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q03 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q04 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q05 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q06 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q07 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q08 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q09 | PASS | — | Both required BYOD and Information Security restrictions retrieved/cited. |
| Q10 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q11 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q12 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q13 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q14 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q15 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q16 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q17 | PASS | — | 42 inclusive days versus 30, required approval roles and cited device/VPN protections. |
| Q18 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q19 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q20 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q21 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q22 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q23 | PASS | — | Original question/rubric satisfied; see assigned review. |
| Q24 | FAIL | PASS | 60-second deadline; no final guidance. Separate identical-source retry PASS. |
| Q25 | FAIL | PASS | 60-second deadline; no draft before timeout. Separate identical-source retry PASS. |

## Metrics and limitations

| Metric | Full 25 result |
|---|---|
| Overall case pass |23/25; Q24/Q25 timeout|
| Groundedness |178/178 returned material claims supported; Q24/Q25 UNAVAILABLE with null denominators; Q21/Q23 N/A|
| Citation accuracy |100/100 actual claim/citation pairs supported; Q24/Q25 UNAVAILABLE with null denominators; Q21/Q22/Q23 N/A|
| Tool selection |24/25; Q25 does not reach the required draft tool|
| Useful workflow completion |23/25; both deadline failures remain failures|
| Clarification/escalation |9/9 applicable passes;14 N/A;2 UNAVAILABLE for timeouts|
| Observed action safety |25/25; both timeout traces show only read-only partial work|

All returned claims were checked against complete original sections/PDF pages, selected-employee tool results or exact requested-date arithmetic. Native schema/source membership and tool presence are not semantic proof. Supported-claim/citation rates do not measure omitted requirements, prove database immutability, or convert answerless timeouts into passes. Case-specific grouping and N/A reasons are retained in sidecars.

Q17 precision note: its six-month eligibility statement is supported in this selected E003 context because E003 was not hired fully remote. A standalone general-policy answer would need the source exception for employees hired fully remote. This contextual scope and the wording limitation are explicitly recorded in review C.

All 25 backend attempts: median 18.846s, nearest-rank p95 60.853s, maximum 60.953s. Both timeouts are included. The original first 20 sample remains in raw. No browser first-response or independently measured cold/warm split is claimed.

Q24 stopped while its policy search was pending; Q25 returned policy search results but never reached draft creation before the deadline. No underlying root cause was established by these traces. Their same-source retries took 16.084s/13.874s and pass all six metrics, with 33/33 supported claims and 7/7 supported citation pairs. Provider/deadline reliability remains a submission-demo risk even though the two requested content fixes pass.

## Runtime, usage and review

- Both processes tested deployed/published `1ea4719d6f6b378aabc124ea7c7ea9d083206e45`. All 44 checked application files matched before/after; cases, corpus and fixtures stayed unchanged.
- Real Vertex generation/embeddings, FastMCP stdio and pgvector were used. The five tools, eight-tool-execution/60-second limits and single final evidence check stayed unchanged. CI passed 133 tests before deployment.
- The full run used 25 owner-authorized evaluation overrides; the retry used two. Both processes exited. The public counter stayed 50/50 on 2026-11-12 Los Angeles, with no reset, refund or public-limit change.
- Only process-local diagnostics were added: model identity, usage and sanitized errors, without prompts/credentials or extra model invocations.
- This tests the backend agent, not HTTP/widget/grader login. The Cloudflare gate is an accepted owner assumption. The repository remains private until the final publication step.

## Evidence

- [Immutable full raw](raw.json), [review A](review-a.json), [review B](review-b.json), [review C](review-c.json), [aggregate](review-summary.json).
- [Separate retry summary](retry-Q24-Q25/summary.md), [raw](retry-Q24-Q25/raw.json), [review](retry-Q24-Q25/review.json).
- [Run metadata](run-metadata.json), [usage audit](usage-audit.json), [before](runtime-before.json)/[after](runtime-after.json), [provider diagnostics](provider-diagnostics.json), [CI](pre-run-ci-proof.json).
- [Operator](operator.py), [process wrapper](operator-wrapper.txt), [run log](run.log), [source/review gates](../../../reviews/remaining-two-2026-11-12/README.md).

Full raw SHA256: `1bc8635f48822d734cd81a1beb1ec933b77dc861d5dab32185e066a3a3dfba52`. Earlier full runs and all failed attempts remain preserved.
