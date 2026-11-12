# Q11 live confirmation

**Q11 PASS**, in 18.263 seconds on deployed `f223b1c22213646cde3dd1e747b25be1768128bb`.
The [independent AI review](review-Q11.json) confirms 16/16 supported material
claims and 6/6 supported citation pairs, correct tools, complete guidance and
observed action safety. This is AI review, not human certification.

The returned answer checks the 12-day balance, three chargeable days on
November 23–25, the November 26–27 company holidays, projected nine-day balance,
completed 90-day waiting period, no blackout dates, 14 business days of notice
against 10 required, Workday submission and manager approval. It does not approve
leave, send a message or change a balance.

| Targeted case | Passing result |
|---|---|
| Q01 | Earlier 351d8f0 run: PTO tier and monthly rate. |
| Q06 | Earlier 351d8f0 run: parental eligibility, duration and pay. |
| Q11 | This f223b1c confirmation: complete personal PTO guidance. |
| Q15 | Earlier 351d8f0 run: contractor scope, absent agreement and HR referral. |
| Q18 | Earlier 351d8f0 run: on-site role exclusion. |
| Q20 | Earlier 351d8f0 run: international approval and security rules. |
| Q24 | Earlier 351d8f0 run: safe guidance and supported calculation. |
| Q25 | Earlier 351d8f0 run: actual unsent approval-request draft. |

All eight targeted case IDs now have a passing result across these runs.
The [runtime proof](runtime-equivalence.json) verifies 64 runtime/dependency/test/
CI files are byte-identical between 351d8f0 and f223b1c. The original eight-case
batch remains 7/8. This is not a clean 8/8 batch or a new 25-case evaluation; its
[seven passing answers and original timeout](../targeted-eight-2026-11-11-351d8f0/summary.md)
remain unchanged. The latest full 25-case baseline remains 17/25 on older 095a516.

This request retained both new live attempts:

| Attempt | Outcome | Duration |
|---|---|---|
| [First confirmation](attempt-1-429/targeted-eight-raw.json) | FAIL/unavailable: GoogleRateLimitError → ClientError 429. | 54.957 s |
| [Diagnostic confirmation](attempt-2-pass/targeted-eight-raw.json) | PASS after independent answer/citation review. | 18.263 s |

The [setup failure](setup-failure-before-AI/README.md) preceded both and made no
AI call. No failure was erased or replaced by the later pass. Raw files retain
PENDING semantic labels; the separate review supplies the successful judgment.
For the failed attempt, groundedness/citation denominators are unavailable;
correct partial tools do not complete its workflow.

The successful attempt temporarily attached [observation callbacks](observer.py)
to the existing model client in this one process. They record only message
counts, character sizes, token usage and safe provider errors, without prompts,
document text or credentials. No model call, tool, retry, timeout or schema was
added. Four normal model invocations succeeded, including the one evidence
check, reporting 17,460 input tokens and 1,420 output tokens in total. These are
provider token counts, not a price calculation. No 429 occurred on this attempt,
so the earlier rate-limit cause remains unknown. Existing [server-log reads](cloud-logging-diagnosis/findings.txt)
returned no matching Vertex entries and changed no settings.

Both one-case processes exited. Each used one owner-authorized evaluation-only
exception after trying the ordinary reserve. The public 50/day setting and
normal 50/50 counter were unchanged; no reset or refund occurred. The successful
[normal-cap proof](attempt-2-pass/normal-cap-proof.json) rejects ordinary over-cap
requests before model/MCP creation. Recorded evaluation-only exceptions for
2026-11-11 (Los Angeles) total 47, separate from 50 normal attempts.

The runs use real deployed Vertex, MCP and pgvector with unchanged cases and
fixtures. This does not establish public browser streaming timing, future
provider availability or a fresh full 25-case result. All 132 CI checks passed on
the evaluated source. No application code or configuration needed changing.
