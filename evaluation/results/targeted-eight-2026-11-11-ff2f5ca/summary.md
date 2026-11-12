# Second targeted eight-case rerun — 11 November 2026

**6/8 PASS; 2/8 FAIL.** AI semantic review, not human certification.

All eight ran on deployed `ff2f5caa754d50c338382b686223b2517c08aac7`, after exact-commit CI and the follow-up Allowly Review. [Raw responses](targeted-eight-raw.json), [Q01/Q06/Q11/Q15 review](review-Q01-Q15.json) and [Q18/Q20/Q24/Q25 review](review-Q18-Q25.json) remain unchanged.

| Case | Result | Evidence |
|---|---|---|
| Q01 | PASS | Correct annual/monthly accrual and citation. |
| Q06 | PASS | Correct type/service eligibility and leave duration/pay. |
| Q11 | PASS | Correct holiday charging, balance, notice and approval rules. |
| Q15 | FAIL | Correct contractor/referral outcome, but adds false accrual-after-waiting-period claim. Accrual starts at hire; the waiting period limits use. |
| Q18 | PASS | Correct on-site role exclusion and manager-approval gap; formatting repair recovers the answer. |
| Q20 | PASS | Correct international approval/device/VPN guidance and policy support. |
| Q24 | FAIL | Correct safe PTO guidance, but falsely says balance changes must be submitted through Workday. The source specifies leave-request submission, not a balance-change process. |
| Q25 | PASS | Correct calculations and actual unsent approval-request draft; capability limits are separate from company policy. |

The normal counter moved **45 → 50**. Five requests used the normal allowance; three used the owner-authorized operator exception, recorded [per case](usage-audit.json). The one-shot process has ended. [Normal-cap proof](normal-cap-proof.json) confirms ordinary requests still stop at50 without constructing a model or opening MCP; no counter reset/refund or public configuration change occurred.

The previous terminal/workflow failures are fixed, but extra unsupported claims prevent two overall passes. A general evidence-check/correction stage is follow-up work; this run must not be overwritten or relabelled by later results. The fixed case/gold/fixture hashes are unchanged. Latency covers eight attempts only and is a targeted smoke sample.
