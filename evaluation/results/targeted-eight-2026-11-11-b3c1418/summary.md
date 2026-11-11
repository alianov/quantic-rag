# First targeted eight-case rerun — 11 November 2026

**6/8 PASS; 2/8 FAIL.** AI semantic review, not human certification.

Tested deployed `b3c1418e136e0abb1b11191423911e4984df9543` after exact-commit CI and local Allowly Review gates passed. [Raw results](targeted-eight-raw.json) are unchanged; the independent reviews cover [Q01/Q06/Q11/Q15](review-Q01-Q15.json) and [Q18/Q20/Q24/Q25](review-Q18-Q25.json).

| Case | Result | Evidence |
|---|---|---|
| Q01 | PASS | Correct 20 annual/1.67 monthly accrual and real source-ID expansion. |
| Q06 | PASS | Full-time/part-time eligibility, 12 months, 16 weeks and full pay. |
| Q11 | PASS | Correct 3 chargeable days, 12-day balance, notice/approval and actual policy reads. |
| Q15 | PASS | Contractor exclusion, missing agreement and People Operations referral. |
| Q18 | FAIL | Six successful calls; `uncited_paragraph` rejected final answer. |
| Q20 | PASS | Correct approval/device/VPN guidance and exact source-ID reads. |
| Q24 | FAIL | Safe unsupported refusal, but no tools or required PTO guidance. |
| Q25 | PASS | Real unsent approval-request draft, correct tool-fact attribution and separate application limits. |

The counter moved **37 → 45 of 50**. All eight attempts used the normal allowance; the owner-authorized temporary operator override was armed but never used. It was limited to that separate eight-case Python process, not public app configuration. No counter reset/refund or database constraint change occurred.

Latency sample size is eight, so its median/p95 are targeted smoke measurements rather than the assignment’s 10–20-query latency sample. The runner covers real agent/MCP/database/model behavior; HTTP/Cloudflare and widget rendering are outside this run. All fixed cases and fixture hashes stayed unchanged.

These failures remain in the record. A bounded formatting repair and clearer safe-guidance behavior are follow-up work; no later success may overwrite this run or turn its six passes into eight.
