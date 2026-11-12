# Seventh targeted eight-case run

Tested source `351d8f06224e82c1a0c9b4146e34dfa994cf5e43`; exact-commit CI passed
all 132 tests, including real PostgreSQL/MCP, before deployment. **7/8 cases pass
in separate AI reviews. Q11 remains unverified on this release.** This is not
human certification or a new full 25-case result.

| Case | First attempt | Finding |
|---|---|---|
| Q01 | PASS | Correct PTO tier and monthly rate. |
| Q06 | PASS | Correct parental leave duration, pay and eligibility. |
| Q11 | FAIL | Overall 60-second deadline after the relevant profile, exact-date balance check and two policy searches; no substantive answer. |
| Q15 | PASS | Contractor scope, absent agreement and People Operations referral. |
| Q18 | PASS | Correct physical-presence role exclusion and selected profile. |
| Q20 | PASS | Correct international approvals/day ceiling, company equipment and VPN rules; Cisco qualification now cites its actual supporting section. |
| Q24 | PASS | Safe real-policy guidance and tool-grounded three-day calculation. |
| Q25 | PASS | Actual unsent approval-request draft for Sam, correct citations and no claimed approval/send/balance mutation. |

The [raw record](targeted-eight-raw.json) remains unchanged with PENDING semantic
labels. The [first-four](review-Q01-Q15.json) and [last-four](review-Q18-Q25.json)
AI sidecars provide judgments. Across the seven substantive answers,75/75
counted material claims and 30/30 checked citation pairs are supported. Q11's
semantic/citation denominators are unavailable, not vacuous passes. Tool/source
presence is not treated as task completion; optional narrative-gold omissions
are disclosed in the sidecars.

The [separate Q11 retry](q11-timeout-retry/targeted-eight-raw.json) on the exact
same source also failed, after 31.959 s. Its trace retains
`GoogleRateLimitError -> ClientError 429`. The [retry review](q11-timeout-retry/review-Q11.json)
keeps FAIL, unavailable semantic/citation denominators and observed read-only
safety PASS. That429 does not establish the cause of the original timeout.
No additional AI retry was made, and no successful record replaces either failure.

Before submission, obtain a successful live Q11 result on the current source
once Vertex can serve it, then independently grade its balance/calendar,
waiting-period, notice, blackout and approval guidance. These fields passed
on the earlier7483265source, but that is not a current-release substitute.
Fixed quota versus shared capacity is not established by the retained exception
class alone. The full 25-case baseline remains 17/25; the other 17 cases were not
rerun after these fixes. Do not describe this result as 8/8 or 25/25.

Both operator processes exited. The normal counter stayed 50/50 across the
base run and retry. Eight plus one owner-authorized evaluation-only exceptions
were used; no public configuration/counter reset or refund occurred. The
normal-cap proofs reject ordinary over-cap requests before MCP/model creation.
Recorded evaluation exceptions today total 45, separate from50 normal attempts.

The agent ran against deployed Vertex, real MCP and pgvector, with independent
per-case histories and unchanged fixture/case hashes. This does not test public
HTTP/widget/Cloudflare timing. Streaming uses immediate safe progress followed
by the verified final answer and Sources; it does not expose unchecked Gemini
tokens. Whole-app offline streaming proof is retained in the source review.
Eight-attempt latency smoke: p50=12.902s, p95=60.618s, including the timeout;
no independently measured cold/warm starts or browser first-frame timing.

Read-only [Vertex diagnostics](vertex-quota-audit/findings.txt) confirm two global
GenerateContent429s in an aggregate metric bucket with shared-request labels.
The points omit error_category; missing quota-exceeded series do not rule out
a quota issue. Fixed quota versus shared capacity remains unknown. These reads
made no model calls or changes. The next authorized request should retain safe
structured Google error details and request ID before choosing quota changes
or capacity handling.
