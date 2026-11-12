# Fifth targeted eight-case run

Source `a25a1f4ded42e841fe3a49e55575badc41c2b805`; exact-commit CI and deployment
passed before the run. **6/8 cases pass in separate AI reviews, not human certification.**

| Case | Result | Finding |
|---|---|---|
| Q01 | PASS | Correct PTO tier and rate. |
| Q06 | PASS | Correct parental leave duration/pay and eligibility. |
| Q11 | FAIL | Correct tools and calculations, but final guidance omits the personal waiting-period and blackout outcomes. |
| Q15 | PASS | Correct contractor exclusion, missing agreement and People Operations referral. |
| Q18 | PASS | Correct on-site role exclusion and synthetic profile. |
| Q20 | PASS | Required international approval, company equipment and VPN; no approval invented. |
| Q24 | PASS | Safe cited guidance, actual calculation and app capability note. |
| Q25 | FAIL | Unnecessary employee clarification despite a valid selection; no draft call or draft returned. |

[Raw output](targeted-eight-raw.json) retains PENDING semantic labels; the separate
[first-four](review-Q01-Q15.json) and [last-four](review-Q18-Q25.json) reports
supply the judgments. Q11's explicit check rubrics were reviewed conservatively:
tools performed the checks, but the response did not explain the personal results.
Q25 is answerless; semantic groundedness/citation denominators are unavailable,
not vacuous passes. No real send, approval or balance change was observed.

All eight requests returned. The normal allowance stayed50/50; all eight used
the owner-authorized process-only exception. [Normal-cap proof](normal-cap-proof.json)
confirms no MCP/model creation when an ordinary request is over quota. The
operator process exited; no public setting/counter was reset or refunded.
This brings recorded operator exceptions today to27, separate from50normal attempts.

Streaming's whole-app offline proof is in the source review. This evaluator
uses the deployed agent directly and does not measure public browser/Cloudflare
first-frame timing. The latest full25baseline remains17/25; this is not a fresh25/25.

Eight-request latency smoke: p50 12.040s, p95 44.616s.
