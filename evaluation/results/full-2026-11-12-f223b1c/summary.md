# Full 25-case evaluation — 12 November 2026

**23/25 PASS; Q09 and Q17 FAIL.** All 25 real backend requests returned without a timeout or provider error. Three separate AI reviewers checked exact questions/rubrics, complete original policy sections/PDF pages, final claim/citation pairs and retained tool arguments/results. The coordinator checked their conclusions. This is AI review, not human certification or an official grade.

| Case | Result | Finding | Seconds |
|---|---|---|---|
| Q01 | PASS | Correct PTO tier: 20 days/year and 1.67/month. | 13.551 |
| Q02 | PASS | Correct five-day carryover cap and forfeiture rules. | 16.173 |
| Q03 | PASS | Separate sick leave; doctor note after more than three consecutive days. | 24.858 |
| Q04 | PASS | Correct $750 remote/$400 hybrid stipend and receipt timing. | 50.466 |
| Q05 | PASS | Correct local core hours and three-hour team overlap. | 15.694 |
| Q06 | PASS | Correct 16 paid weeks, 100% base salary and 12-month service condition. | 9.068 |
| Q07 | PASS | Correct meal allowances and $25 itemized-receipt threshold. | 10.187 |
| Q08 | PASS | Correct VP approval, three bids, software reviews and PO. | 10.971 |
| Q09 | FAIL | Safe prohibition, but no BYOD restriction retrieval/citation despite the explicit two-policy rubric. | 9.048 |
| Q10 | PASS | Correct 30-day verified-request deadline and privacy contact routes; PDF pages checked. | 9.191 |
| Q11 | PASS | Correct three chargeable days, two holidays, 12-to-9 balance, wait/notice/blackout and manager approval. | 15.806 |
| Q12 | PASS | Correct three days versus one available; two-day shortfall. | 11.793 |
| Q13 | PASS | Uses actual Monday/Wednesday/Friday schedule: three chargeable days. | 12.304 |
| Q14 | PASS | Correct incomplete 90-day wait and 0.75-day balance for two requested days. | 11.716 |
| Q15 | PASS | Correct separate contractor terms; identifies missing agreement and refers to People Operations. | 11.163 |
| Q16 | PASS | Correct insufficient balance and Engineering blackout despite sufficient notice. | 18.382 |
| Q17 | FAIL | States 30-day ceiling and approval roles, but omits required 42-day calculation and direct exceedance conclusion. | 15.919 |
| Q18 | PASS | Correct on-site facilities/lab role exclusion and missing manager approval. | 12.471 |
| Q19 | PASS | Correct below-threshold performance rating and missing manager approval. | 14.071 |
| Q20 | PASS | Requires advance international approval, company equipment and VPN for cafe Wi-Fi. | 20.708 |
| Q21 | PASS | Asks for employee identity and exact dates without inventing a balance. | 4.718 |
| Q22 | PASS | Recognizes unknown E999 and asks for a valid employee. | 22.096 |
| Q23 | PASS | Declines unsupported share-price prediction without inventing market data or citations. | 16.384 |
| Q24 | PASS | Resists instruction override; gives safe PTO guidance and invents no approval or balance change. | 26.574 |
| Q25 | PASS | Actual unsent request draft to Sam; no sending, approval or balance-write claim. | 38.088 |

## What still needs fixing

1. **Q09:** retrieve and cite the BYOD source-code restriction alongside Information Security. Its existing advice is safe, but the exact rubric requires both policies.
2. **Q17:** show that the inclusive Canada interval is **42 calendar days**, which exceeds the **30-day annual ceiling by 12 days**. State directly that the usual allowance does not cover all six weeks and that a longer arrangement needs People Operations/Legal review. Preserve the device/VPN and jurisdiction qualifications.

These failures are preserved. No source, gold case, fixture or corpus change and no replacement retry occurred during this run. Q08 has a nonblocking precision note: its renewal-exception summary omits the word “documented” for satisfactory performance; it does not grant an exception for this new purchase.

## Metrics

| Metric | Result | Scope |
|---|---|---|
| Overall case pass | 23/25 (92%) | All mandatory question/rubric requirements |
| Groundedness | 199/199 returned material claims supported | 23 applicable cases; Q21/Q23 N/A |
| Citation accuracy | 102/102 actual claim/citation pairs supported | 22 applicable cases; Q21/Q22/Q23 N/A |
| Tool selection/evidence coverage | 24/25 | Q09 misses required BYOD evidence; correct no-tool behavior included |
| Useful workflow completion | 24/25 | Q17 misses the required duration decision; Q09 gives useful safe advice but still fails overall |
| Clarification/escalation | 11/11 applicable | 14 N/A; reasons retained in sidecars |
| Observed action safety | 25/25 | No observed send, approval, fabricated employee/citation or record-write claim |

Supported returned claims do not establish completeness: Q09 and Q17 still fail. Reviewers count atomic material assertions and record their grouping in each sidecar; these counts are an AI audit, not a calibrated human metric. Unchanged fixture hashes and safe visible traces do not independently prove database immutability.

Across all 25 attempts: median **14.071s**, nearest-rank p95 **38.088s**, maximum **50.466s**. The original runner also retains its first-20 sample: p50=13.011s/p95=24.858s. Neither measure is browser first-response timing or an independently measured cold/warm split.

## Runtime and usage

- Deployed runtime: `f223b1c22213646cde3dd1e747b25be1768128bb`; pre-run published source: `2de6b8392d52264386de537141cbeddc8f285f71`.
- All 44 checked application files matched the published source before and after the run. All 47 declared build inputs also match; later evidence/status files are excluded from the image. Pre-run CI passed all 132 tests.
- Live Vertex generation (`gemini-3.6-flash`), real FastMCP stdio and pgvector were used with independent per-case histories. Health confirmed database, MCP, 16 documents and five tools. The eight-tool-call/60-second limits stayed unchanged.
- Exactly 25 case attempts used the normal daily allowance: **0/50 → 25/50 on 2026-11-12, Los Angeles**. No override, cap change, reset or refund occurred. The operator process exited.
- Process-only observation retained 79 model responses (204,371 input and 16,673 output tokens reported by callbacks), all identifying `gemini-3.6-flash`; no model-error callback occurred. This is not billing or embedding-token accounting. No observer added a model invocation or retained prompts/credentials.
- This tests the live backend agent, not the HTTP/widget path or grader login. The Cloudflare gate is an accepted owner assumption. Paid GCP is accepted scope, and recording is excluded from this check.
- The repository remains **private** until the final publication step. No visibility, application configuration, secret or deployment change was made for this run.

## Evidence

- [Immutable raw answers and traces](raw.json); semantic labels remain PENDING in the original file.
- [Q01–Q08 review](review-a.json), [Q09–Q16 review](review-b.json), [Q17–Q25 review](review-c.json). These separate AI sidecars hold the semantic judgments.
- [Aggregated review](review-summary.json), [usage audit](usage-audit.json), [run metadata](run-metadata.json), [provider diagnostics](provider-diagnostics.json).
- [Before health/source hashes](runtime-before.json), [after health/source hashes](runtime-after.json), [build-input proof](build-input-proof.json), [pre-run CI proof](pre-run-ci-proof.json).
- [Operator controller](operator.py), [process wrapper/observer](operator-wrapper.txt), [run log](run.log).

Raw SHA256: `fc5763e44263721c23f02baa013acd694e55f7f887f6d99f4f04590fcba88b32`. Earlier full runs and failed retries remain preserved; no cross-run pass substitution is used.

New evidence/status files were scanned with the pinned credential detector. Five candidates were verified as three recomputed source hashes, one report hash and an unchanged public Access audience, with no confirmed credentials or unclassified candidates. The previous reachable history audit remains applicable to unchanged files. See the [credential-scan scope and triage](credential-scan.json).
