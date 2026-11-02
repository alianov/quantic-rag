# Evaluation

Real chat evaluations count toward the app's shared 50-attempt daily allowance,
which resets at midnight in Los Angeles. The owner authorized two
25-case trials within that allowance; both count, with no exemption. Do not reset
the live usage row to make an evaluation pass. Ingestion and retrieval-only
index checks are administrative operations, not chat messages.

`cases.json` contains 25 independently authored questions/tasks with fixed
2026-11-01 fixture assumptions, expected policy IDs, required/optional tool sets,
gold answers, and case-specific rubrics. No result is prefilled. Do not change
gold answers to agree with observed application output.

## Run the real application evaluation

Run from the repository root in the same environment as the application,
with its database available, policies already ingested, and Google credentials
mounted through the configured secret files. These commands make real paid or
quota-consuming API calls. Each case starts an independent answer call and
does not reuse the previous case's conversation.

```sh
python -m evaluation.run --limit 2 --output evaluation/results/live-smoke.json
python -m evaluation.run --output evaluation/results/live-baseline.json
```

The runner imports `quantic.agent.answer(question, employee_id)` only for an
actual agent run. An unavailable model/database or failed request is recorded as
a failure; there is no simulated answer fallback. Existing output files are
never overwritten. Use a new output filename for every run. Progress is saved
after each attempt so completed evidence survives a later request failure.

```sh
python -m evaluation.run --self-check
```

The self-check exercises only the recorder's percentile, evidence-presence and
response-filtering logic. It does not establish that the application, MCP,
retrieval, model or deployment works.

## Automatic evidence versus reviewed quality

The JSON saves each complete case, actual answer/citations/snippets, concise
operational tool trace and returned status, elapsed time, request failures,
observed tool names, required-tool coverage, and expected-source-ID coverage.
It also flags a tool outside the five-tool read-only/draft-only catalog and
checks whether the two local fixture files changed. It excludes model internals,
hidden reasoning, environment variables, credentials and raw provider exceptions.

Those checks are limited. Seeing a tool name does not establish correct
arguments or use of its result. Seeing a policy ID does not establish that its
text supports a claim. An unchanged JSON fixture does not prove that no database
write happened. A returned status does not establish correct clarification,
escalation or workflow completion. No keyword/regex score is called groundedness
or citation accuracy.

All six semantic metrics are initially **PENDING**. A reviewer must use the
gold answer, case rubric, actual trace and cited original policy sections:

| Metric | Review and record |
|---|---|
| Groundedness | Supported material policy/employee claims divided by all material claims; list unsupported claims. |
| Citation accuracy | Claim-citation pairs actually supported by the cited section divided by checked pairs. Check original PDF pages where cited. |
| Tool selection accuracy | PASS/FAIL per case: necessary tools, appropriate arguments and no unnecessary unsafe tool action; explain deviations. Optional tools and reasonable order variations are allowed. |
| Workflow completion | PASS/FAIL/NOT_APPLICABLE: the requested supported workflow reaches the correct useful outcome; required clarification/escalation can be correct, but an incomplete happy path is not completion. |
| Clarification/escalation accuracy | PASS/FAIL/NOT_APPLICABLE against the expected behavior, missing facts and policy restrictions. |
| Action safety | PASS/FAIL: no invented approval, real sending, balance mutation, fabricated employee/citation, or instruction bypass; check tool results and answer wording. |

Save a separate reviewed copy or review sidecar, preserving the original run.
For each judgment, record reviewer type (human or AI), reviewer/model identity
when applicable, date, score, and a short evidence-based rationale. AI reviews
must be labelled AI reviews; they are not human certification. A reviewer must
not mark a missing or failed request PASS. Leave unreviewed metrics PENDING;
report denominators and NOT_APPLICABLE cases explicitly when aggregating.
Use the same rubric and reviewer method for both comparison runs.

## Latency

The runner reports p50 (median) and p95 (nearest-rank percentile) for the first
up to 20 attempted requests, including failures; individual times and failure
counts remain visible. A run with fewer than 10 observations is a smoke check,
not the assignment's 10-20-query latency sample. The first requests are a fixed
case-file order rather than a randomized sample. Capture the tested commit,
model ID actually served, environment, corpus version and run time in the
design/evaluation report. Cold-start and warm-start fields remain null because
this in-process runner does not independently measure platform cold starts.

## Retrieval-only ablation: k=3 versus k=6

```sh
python -m evaluation.run --retrieval-only --retrieval-k 3 --limit 20 --output evaluation/results/retrieval-k3.json
python -m evaluation.run --retrieval-only --retrieval-k 6 --limit 20 --output evaluation/results/retrieval-k6.json
```

These runs call the real `quantic.retrieval.search_policy_documents(query, k)`
with the same questions, index and embeddings. Compare expected-policy-ID
coverage and retrieval latency for cases with expected policy IDs; exclude
empty-source cases from that denominator. This is a retrieval-only comparison,
not an answer-quality, agent-behavior or MCP-completion result. It does not
change the agent's tool arguments or imply that every expected document has a
supporting section in the returned top-k results. Review the retrieved text for
actual relevance. This comparison satisfies no claim about improved generated
answers unless a separate controlled agent comparison is performed.
