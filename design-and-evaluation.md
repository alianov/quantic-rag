# Design and evaluation

## Purpose and evidence status

Druim is fictional. The core handbook is an AI-assisted adaptation of
selected Clef CC0 concepts with newly authored company procedures. CA and NY
supplements summarize selected official guidance; sources.md records provenance.
The replacement corpus has no inherited evaluation scores. The [fresh deployed run](evaluation/results/druim-2026-11-13-20c7981/summary.md) on `20c7981` passes 23/25 in independent AI review; Q15 timeout and Q16 missing clarification remain. First 20-request p50/p95 is 13.746/59.677 seconds, including failures. Usage ended 49/50 without override.

Current deployment `4a01ca1` adds shorter intermediate drafts and checked tool-assisted clarifications. The [Q15/Q16 targeted rerun](evaluation/results/druim-q15-q16-2026-11-13-4a01ca1/summary.md) passes 2/2; this is separate from the unchanged 23/25 full baseline.

## Flow

The AnythingLLM widget calls an authenticated FastAPI adapter. A bounded LangChain
loop calls five actual stdio MCP tools. Policy passages come from PostgreSQL
pgvector cosine search with 768-dimensional Vertex embeddings. A final evidence
check validates directly supporting citations before the final answer is saved.
The widget shows a labelled live draft during generation, then replaces it with
the checked result. Drafts, tool arguments and hidden reasoning do not enter history.
Source freshness, employee identity binding, draft-only actions, the shared daily
allowance, eight-tool budget and 60-second deadline remain in force.

## Corpus and applicability

There are 15 policies in four formats. Each has an ID, version, effective date and
explicit US/CA/NY jurisdiction. HTML is parsed to visible text, PDF pages retain
physical page numbers, and headings define sections. Text is split around 1600
characters with 160-character overlap. Version identity binds content, path,
embedding setup and parsing profile. Attribution and the Clef license sit outside
the indexed corpus so license boilerplate is not mistaken for company policy.

Schema migration 003 adds jurisdiction. Search and section reads allow US plus
the requested state only. For a selected employee the server binds both tools to
the recorded work state, hides that argument from the model, and overwrites a
conflicting tool argument. Missing work state returns clarification before model
work. Generic comparisons without a selected employee may search CA and NY
separately. Supplements override core only on the topics they address. Local
rules and other-state applicability need People Operations review.

Ingestion publishes complete document versions atomically. Only after every
source was parsed and every changed document successfully embedded and published
does it delete indexed documents absent from the replacement corpus. A failed
replacement cannot trigger that cleanup. Deployments must pause traffic during
corpus replacement: publication is atomic per document, not across the whole set.
Removed documents and their chunks are deleted, including the old student corpus.
A source rollback requires matching corpus re-ingestion, not only an image change.

## Tool boundaries

| Tool | Purpose |
| --- | --- |
| search_policy_documents | Retrieve core plus applicable state evidence; query, k and jurisdiction |
| get_policy_section | Expand a retrieved chunk's exact section within the same allowed scope |
| lookup_employee_profile | Read one selected fictional profile |
| check_pto_balance | Calculate vacation dates, balances and actual notice; no policy decision |
| draft_hr_email | Produce an explicitly requested unsent manager-message draft |

The calculator has no policy reference, vacation waiting gate, department
blackouts or employment-type entitlement decision. The core handbook permits
requests for earned vacation from hire. The model retrieves eligibility and
company procedures; notice/approval assessments require an exact governing quote.
Missing terms remain UNKNOWN, and approval remains UNCONFIRMED without records.
The calculator is never evidence of a sick/safe/prenatal balance. Fixtures remain
fixed snapshots, with no future accrual or HR writes.

## Evaluation plan

The 25 new cases in evaluation/cases.json cover core benefits, CA/NY distinctions,
separate leave types, attribution-relevant PDF rules, schedule/holiday arithmetic,
remote-work dates and approvals, missing location, unknown employee, refusal,
injection resistance and unsent draft safety. Gold answers were written from the
new policies before running the application. Do not fit expectations to outputs.

The recorder saves real answers and operational evidence, not model internals.
Tool/source presence is not semantic correctness. Groundedness, citation accuracy,
tool selection, workflow completion, clarification/escalation and action safety
need explicit review. Record the corpus hash and exact source revision with each
run. Compare k=3 and k=6 on identical questions, work-state scope and corpus;
retrieval-only coverage is not generated-answer quality. Latency uses the first
up to 20 attempts including failures. No current live metrics are claimed.

See evaluation/README.md for commands and review requirements. Offline unit tests
use scripted models; database integration needs disposable pgvector PostgreSQL.
They establish software behavior, not that a model consistently answers correctly.
