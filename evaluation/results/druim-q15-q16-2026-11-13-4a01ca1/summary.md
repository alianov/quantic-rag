# Q15/Q16 fixes and targeted live verification — 13 November 2026

**2/2 PASS in independent AI review on deployed `4a01ca128a8b08f5deeb0e05ae4a1c128238d5cd`.** This is a two-case rerun, not a fresh 25/25 batch. The prior [full Druim baseline](../druim-2026-11-13-20c7981/summary.md) remains 23/25 on its original source.

| Case | Result | Actual outcome | Elapsed |
|---|---|---|---:|
| Q15 | PASS | Contractor agreement governs; agreement is missing; zero balance does not decide entitlement; People Operations referral, with supporting PTO section. | 11.875 s |
| Q16 | PASS | Asks exact start/end dates and work destination, preserves actual selected on-site-role fact, and refers alternatives/accommodations to People Operations without deciding or approving. | 9.640 s |

## Implementation and checks

The intermediate tool-loop draft has a 900-token cap and concise handoff instructions. The final evidence checker keeps 2,500 tokens, with the existing eight-MCP-execution/60-second request bounds and native retry settings. This reduces unnecessary generation work; these two samples do not prove general latency reliability.

The checker extracts validated missing remote-request details. Code renders the clarification and uses only a successful selected-employee lookup for on-site context. Tool-assisted initial clarifications also pass through the same checker; otherwise they could return early without the required known-role context. Profile-only context needs no policy freshness query; retrieved policy evidence must still be current. No-context clarifications skip the extra checker.

Regressions cover the native SDK token cap, invalid detail fields, conflicting profiles, initial clarification after tools, lookup-only context and stale-source rejection. Exact-commit CI passed all configured database/MCP, firewall and image checks before deployment. Corpus, fixtures and gold answers were not changed. All 44 checked runtime/source files matched the tested commit before and after; health and 15 active Druim policies remained good.

Q16's final live trace contains an intermediate uncited-paragraph recovery before the correct final clarification. This is disclosed rather than called a clean draft validation. The independent review checks the actual final answer and exact trace.

## Usage and previous attempt

The final operator attempted normal reservations first; both were exhausted. Exactly two owner-authorized process-only evaluation overrides were used. The public counter stayed **50/50**, with no reset/refund or public configuration change. The process ended; the web worker never received the override.

The [first targeted attempt](first-attempt-6bf79d1/raw.json) on `6bf79d1` passed Q15 but still failed Q16 because its initial clarification bypassed the checker and omitted the on-site/People Operations context. Its [1/2 AI review](first-attempt-6bf79d1/review.json) is retained unchanged. That earlier attempt used one normal reservation and one scoped override, taking the public counter 49→50. Across both targeted attempts there were four cases, one normal reservation and three evaluation-only overrides.

The original full-run failures, first targeted failure and final successful rerun are separate measurements. No global current-release 25/25 claim is made. HTTP/widget/Cloudflare sign-in was not newly exercised.

## Evidence

- [Raw two-case outputs](raw.json) and [independent AI review](review.json), not human certification or an official grade.
- [Run metadata](run-metadata.json), [usage audit](usage-audit.json), [model construction audit](model-audit.json).
- [Before](runtime-before.json)/[after](runtime-after.json) runtime proofs, [CI proof](ci-proof.json), [deployment log](deployment.log), [operator](operator.py).
- [SHA256 manifest](sha256.json). Raw semantic review labels stay PENDING; judgments are separate in review.json.
