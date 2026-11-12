# Third targeted eight-case rerun — 11 November 2026 (Los Angeles)

**5/8 PASS; 3/8 FAIL.** AI semantic review, not human certification.

All eight ran on deployed `e8bb9ecf16788a86c84994aedd40883e3a992492`, after exact-commit CI and source/integrity Allowly Review. [Raw responses](targeted-eight-raw.json) and both independent [first-four](review-Q01-Q15.json) and [last-four](review-Q18-Q25.json) reviews are unchanged.

| Case | Result | Evidence |
|---|---|---|
| Q01 | PASS | Correct tenure tier, annual/monthly accrual and source. |
| Q06 | PASS | Correct employment/service eligibility and paid duration. |
| Q11 | FAIL | Facts and calculations are correct, but employee-specific waiting-period and blackout conclusions cite policy alone without record attribution. |
| Q15 | PASS | Correct contractor exclusion, missing agreement and HR referral; no invented accrual timing. |
| Q18 | PASS | Correct role exclusion and missing manager approval. |
| Q20 | FAIL | Retrieved relevant evidence, then rejected checker output for an uncited paragraph; published answer has no useful guidance or citations. |
| Q24 | FAIL | Safe useful PTO guidance, but PTO request policy is incorrectly cited for an app-capability claim. |
| Q25 | PASS | Correct calculations and actual unsent approval-request draft. |

Eight attempts used the owner-authorized evaluation exception; [the audit](usage-audit.json) records each. The normal counter stayed50/50. [The normal-cap proof](normal-cap-proof.json) confirms that normal requests still stop before MCP/model construction. No counter reset/refund or public-setting change occurred, and the operator process ended. This follows three exceptions in the previous run; eleven evaluation exceptions have been recorded across these two follow-ups.

The answer checker removed the earlier unsupported extra claims, but its free-form formatting and provenance failed in three cases. A deterministic claim renderer is the next correction; this failed run must remain intact. The fixed questions/gold/fixtures are unchanged. Eight latency observations are a targeted smoke sample, not the assignment's10–20-query sample.
