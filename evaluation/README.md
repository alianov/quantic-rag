# Evaluation

This is a new 25-case evaluation for the Druim handbook. Old evaluation/results
files and the historical reviews/ archive were removed at the owner's request.
The [fresh live baseline](results/druim-2026-11-13-20c7981/summary.md) passes 23/25 in independent AI review: Q15 timeout; Q16 missing required date/destination clarification. Raw outputs, separate reviews and runtime proofs are retained; no old-corpus scores carry forward.

The [Q15/Q16 follow-up](results/druim-q15-q16-2026-11-13-4a01ca1/summary.md) passes 2/2 on deployed `4a01ca1`. It retains the first failed targeted attempt and uses explicitly authorized process-only quota exceptions after normal reservations fail; the public cap/counter remain unchanged. It is not a new full 25-case run.

The questions and gold answers in cases.json use the fixed 2026-11-01 employee
snapshot. They cover CA/NY applicability, sick versus vacation versus prenatal
leave, new company benefits, vacation math, remote work, clarification, refusal,
injection and unsent-draft safety. The recorder leaves semantic metrics PENDING.

## Offline checks

```sh
python -m quantic.ingest --check
python -m unittest discover -s tests -v
python -m evaluation.run --self-check
node tests/check_chat.js
```

Database integration tests also need a disposable provisioned PostgreSQL/pgvector
database, migrations and QUANTIC_TEST_DATABASE=1. Scripted model tests are not a
live quality evaluation. tests/test_handbook_scope.py covers jurisdiction filtering,
trusted work-state binding and missing-location behavior.

## Fresh live measurements

Run in the application's configured environment after migration and ingestion.
Calls consume paid/quota-limited model usage and the normal shared 50-attempt
chat allowance. Do not reset, bypass or refund the public counter for these runs.

```sh
python -m evaluation.run --output evaluation/results/druim-live.json
python -m evaluation.run --case-ids Q02 Q03 Q04 Q05 Q06 Q11 Q13 Q20 --output evaluation/results/druim-state-check.json
python -m evaluation.run --retrieval-only --retrieval-k 3 --limit 20 --output evaluation/results/druim-k3.json
python -m evaluation.run --retrieval-only --retrieval-k 6 --limit 20 --output evaluation/results/druim-k6.json
```

Every case starts an independent answer. Retrieval-only runs use the same
selected employee work state, or the case's explicit retrieval jurisdiction.
A two-state comparison needs two searches and is excluded from single-query
retrieval-only runs. The report records corpus and case-file hashes. Existing
output files are not overwritten; these are new-corpus results only.

## Review

An ok response, tool name or expected policy ID is not a semantic pass. Review
actual claims against the cited full sections and personal facts against executed
selected-employee tools. Mark groundedness, citation accuracy, tool selection,
workflow completion, clarification/escalation and action safety separately.
Record reviewer type, identity, date, score, denominator and brief evidence.
Missing/failed answers cannot pass. Label AI reviews as AI reviews.

The recorder measures median and nearest-rank p95 of the first up to 20 attempted
requests, including failures. Fewer than ten is a smoke check. Cold/warm platform
starts are not independently measured. Retrieval-only coverage/latency does not
establish generation quality or improved answers. Publish no scores until the
new run has actual outputs and completed review.
