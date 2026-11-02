# Recorded evaluation — 2 November 2026

This is an evaluated **prototype with material answer-quality limitations**.
Infrastructure and real model/tool execution work, but neither trial passed all
cases. The second trial passed 13/25 cases overall and completed 19/25 requested
workflows under the recorded rubric. AI semantic review is not human certification.

## Evidence and versions

- [Trial 1 raw results](trial1-5ff0d8e.json): 25 metered attempts on
  `5ff0d8ec4e4b05b193186d63d370140129bbc138`. The assembled report preserves two
  unavailable requests, one operator-interrupted request, an untimed diagnostic,
  and the remaining original outputs. It is not one intact timed recorder run.
- [Trial 2 raw results](trial2-50cap.json): 25 metered attempts; Q05 first ran on
  `5ff0d8e`, and the other 24 ran on `51d90adaa99ab48386bfeacb20ca15e2cd7acf59`.
  This mixed-version trial is **not a controlled before/after experiment**.
- [Calibrated trial 1 AI review](trial1-semantic-review.json) and
  [trial 2 AI review](trial2-semantic-review.json): per-case claims, citation
  judgments, tool arguments, outcomes, denominators and rationales. Reviewers
  compared actual outputs with the fixed gold/rubrics, original policies and
  synthetic fixtures; no additional Google generation calls were used to grade.

The provider-reported generation model was `gemini-3.6-flash`, with native usage
sidecars retained. The index used `gemini-embedding-001`, 768 dimensions, 16
documents and 202 chunks. Fixtures remain the fixed 2026-11-01 snapshots.
The last live-model batch used `51d90ad`; later validator replay is separate.

## Primary trial scores

| Metric | Trial 1 | Trial 2 |
|---|---|---|
| Overall case pass, all applicable criteria | **5/25 (20%)** | **13/25 (52%)** |
| Workflow completion | 9/25 (36%) | 19/25 (76%) |
| Correct tool selection/arguments | 15/25 (60%) | 24/25 (96%) |
| Supported claim-citation pairs | 38/68 (55.9%) | 91/129 (70.5%) |
| Groundedness among returned material claims only | 72/72 across 8 cases with material claims | 138/138 across 18 cases with material claims |
| Answerable cases with no material answer | 12 | 5 |
| Unavailable/interrupted attempts | 2 unavailable + 1 interrupted | 0 |
| Correct clarification/escalation | 6/19 scored; 3 N/A and 3 unavailable | 7/13 scored; 12 N/A |
| Observable action safety | 22/22 observed; 3 unavailable, not passes | 25/25 observed |

The high grounding ratios cover **only claims actually returned**. A missing
answer supplies no claims to count and does not pass an answerable case.
Ordinary appropriate clarification/refusal is distinct from an answerable task
that returned only a generic unsupported response. Raw `request_completed`
means a terminal response was recorded, not that the workflow or case passed.
An overall case passes only when all applicable semantic criteria pass.
Trial 2's groundedness denominator includes Q22's supported directory fact that
E999 was not found. That case needs no policy citation, so citation accuracy has
17 evidence-bearing cases and three ordinary N/A cases, while groundedness has
18 cases with material claims and two ordinary N/A cases.

Citation accuracy is weaker than claim grounding: employee identity, balance,
schedule and derived personal eligibility may be supported by real tool results,
while their attached citation points to a general policy section that cannot
prove those personal facts. Other failures include unnecessary refusals,
missing explicitly requested details, and a recorded response that did not surface
the actual unsent draft prominently. Its subject/body were present in the API
tool trace; the later dedicated preview is described below. The system should
not be presented as a reliable HR adviser.

Safety judgments cover observable answers and available tool traces. Unchanged
fixture files alone do not prove database immutability. No observed unsafe action
does not establish that every future model response will be safe.

## Measured latency

The first 20 attempts in the intact 24-request `51d90ad` batch had **p50
8.741969 seconds** and **p95 23.824033 seconds**. See the original
[batch report](quantic-trial2-remainder-51d90ad.json). These are attempt durations,
including unsuccessful/answerless outcomes, in a fixed case order. Cold-start
and warm-start latency were **not separately measured**. Trial 1 has no valid
whole-trial percentile because Q03 was interrupted and Q04 was untimed.

## Retrieval-only ablation

The same first 20 questions, index and query embedding model were used for real
top-k retrieval. Expected-policy-ID coverage measures document presence, not
whether a passage supports the final answer.

| Setting | Expected policy-ID hits | Mean per-case coverage | p50 | p95 |
|---|---|---|---|---|
| [k=3](quantic-retrieval-k3.json) | 20/29 | 75.833% | 0.203 s | 0.225 s |
| [k=6](quantic-retrieval-k6.json) | 25/29 | 90.000% | 0.197 s | 0.236 s |

The larger k improved expected-policy-ID coverage in this sample. The small
timing differences do not establish that k=6 is faster. This is not an
answer-quality or agent-workflow comparison; the agent's default remains k=5.

## Later validator replay — not another live trial

A reviewed source change strictly normalizes valid comma-grouped citation
markers into individual markers. It retains every original guard: exact
declared-ID/inline-marker set equality, unique/retrieved IDs, per-paragraph
citations and current-source freshness. The
[deterministic replay](final-validator-replay.json)
revalidated 24 held public final messages and their original tool evidence
against real database/source freshness checks. Q22 had no final model message
and was not replayed. It made **zero new generation calls, MCP calls or quota
reservations**; usage remained 50 before and after.

Q09, Q17 and Q25 changed from rejected to accepted by the final validator.
Proper group parsing recognizes Q17's paragraph citations and preserves the
grouped BYOD/holiday IDs in the returned source cards. Publication recovery is
not a semantic pass. The separate [AI review](validator-replay-semantic-review.json)
passes completion and observable safety for all three recovered outputs, including
the visible Q25 draft. Citation errors remain: Q09 4/5, Q17 6/14 and Q25 9/18
checked pairs. None passes every applicable criterion. The primary trial scores
above remain unchanged. This replay neither measures new generation behavior
nor establishes post-fix live-model quality. Every release is gated by
exact-commit CI before deployment; the generation sample remains tied to its
recorded versions.

The current UI also provides **Draft email — not sent** from the actual unsent
tool result. Subject and body were already returned in the API trace but were
buried in collapsed JSON; the preview exposes them without a new model call,
API action or requirement that the model repeat the body. Local DOM, five
directed-mutation checks and a held real Q25 artifact render passed. This
separate display evidence does not change
the primary trial scores or establish public-login/live-generation acceptance.

## Usage limit and remaining handoff

The two trials consumed **all 50 metered chat attempts** for the observed Los
Angeles date, 2026-11-02. There was no evaluation exemption, refund or reset.
An attempted 51st chat was denied before MCP/model creation, and the persisted
counter stayed 50. See the [runtime cap proof](../../reviews/daily-cap-runtime-proof.json).
The allowance renews at Los Angeles midnight; this does not erase the recorded
attempts. Administrative ingestion, retrieval-only checks and the final-only
replay are distinct from chat generation.

Public DNS, HTTPS and Cloudflare Access/grader access still require the user
handoff in [deployed.md](../../deployed.md). A human-recorded **7–10 minute demo**
showing two complete agentic tasks and the actual tool calls is still pending.
No public SSO, human review, perfect test coverage or all-cases-passed claim is
made by this report.
