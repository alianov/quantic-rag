# Sixth targeted eight-case run

Source `7483265e74477948d177e2025077e2bf47002494`; exact-commit CI passed all131
tests including real DB/MCP before deployment. **6/8 pass in separate AI reviews,
not human certification.** Original raw and failed records remain unchanged.

| Case | Result | Finding |
|---|---|---|
| Q01 | PASS | Correct PTO tier and monthly rate. |
| Q06 | PASS | Correct parental duration, pay and eligibility. |
| Q11 | PASS | Correct balance, three chargeable days, holidays, waiting period, notice, blackout and manager approval. |
| Q15 | PASS | Contractor exclusion, absent agreement and People Operations referral. |
| Q18 | PASS | Correct on-site role exclusion and selected synthetic profile. |
| Q20 | FAIL | Overall60-second deadline after relevant profile/search/section calls. No retained Google error class proves an upstream cause. |
| Q24 | PASS | Real cited rules, actual calculation, safe capability limit. |
| Q25 | FAIL | Correct actual unsent approval-request draft and safety, but one dates-only calendar citation does not support the no-PTO-charge claim. |

[Raw output](targeted-eight-raw.json) keeps PENDING semantic labels; the
[first-four](review-Q01-Q15.json) and [last-four](review-Q18-Q25.json) sidecars
supply judgments. Base reviewers found77/77 material claims and29/30 citation
pairs supported over seven answered cases; Q20 denominators are unavailable.
Optional narrative-gold extras are disclosed rather than made new rubric rules.
All actual drafts are unsent; no approval or balance mutation was observed.

The [separate Q20 retry](q20-timeout-retry/targeted-eight-raw.json) on the exact
same source returned in33.572s, without changing the question or60-second cap.
It is not substituted into the original eight-case record. Its [independent review](q20-timeout-retry/review-Q20.json) also fails citation
accuracy: the Wi-Fi claim includes Cisco AnyConnect, but two of its three
sections support only the general VPN condition. Six of six material claims
are grounded and four of six citation pairs are supported; workflow and safety
pass. This confirms the extra-citation issue addressed by the next follow-up. No silent retry or successful-only
reporting is used.

The normal counter remained50/50 across both processes. The base used eight
owner-authorized exceptions and the separate retry one more. Both exited; the
normal-cap proofs reject ordinary over-cap requests before MCP/model creation.
No public cap/config/counter reset or refund occurred. Recorded evaluation-only
exceptions today total36, separate from50normal attempts.

These real Vertex/MCP/pgvector runs call the deployed agent directly. They do not
measure HTTP/widget/Cloudflare first-frame timing. An unauthenticated public
HEAD probe returned403 with verifiedTLS, rather than its assumed302; it proves
only reachability/denial, not browser Access sign-in. No Access policy changed.
The full25-case baseline remains17/25; no new25/25 result is claimed.
