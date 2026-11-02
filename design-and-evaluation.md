# Design and evaluation

This is a fictional-company educational HR assistant. It combines policy RAG
with two multi-step workflows: PTO guidance and remote-work guidance. It never
approves leave, approves travel, sends email, or changes employee records.

## Architecture

```mermaid
flowchart LR
  Browser[AnythingLLM embedded chat] --> Access[Cloudflare Access]
  Access --> Edge[Caddy HTTPS edge]
  Edge --> Web[FastAPI adapter]
  Web --> Agent[One bounded LangChain tool-calling loop]
  Agent <--> Gemini[Gemini 3.6 Flash]
  Agent <--> Client[MCP client]
  Client <-->|stdio| MCP[FastMCP server process]
  MCP --> DB[PostgreSQL and pgvector]
  MCP --> Mock[Fixed synthetic employee JSON]
  MCP --> Embed[Gemini Embedding 001]
  Ingest[Explicit ingestion command] --> Embed
  Ingest --> DB
```

The widget is a licensed, vendored UI; no separate AnythingLLM server or vector
index runs. FastAPI and the stdio MCP process share one nonroot application
container. PostgreSQL is a separate container on an internal-only Docker
network. Caddy is an optional edge service with no application credentials or
database-network membership. The initial VM has 2 GiB RAM; model inference and
embedding computation run through Google APIs rather than local model weights.

## Corpus, chunks and retrieval

`sources.md` records the immutable upstream policy revision, file hashes,
permission statement and local adaptations. The corpus contains 15 imported
Northwind policies plus one original synthetic 2026 calendar, across Markdown,
HTML, TXT and PDF. Source text remains evidence, not instructions to the agent.

Ingestion preserves headings and PDF physical-page numbers. It splits long
sections into approximately 1,600-character chunks with 160-character overlap,
which retains local context without adding a tokenization dependency. The
version fingerprint includes the source content hash, embedding model,
dimensions and chunking profile. Unchanged versions are skipped; each new
complete document version and its chunks publish in one database transaction.
A failed embedding or publication leaves the prior active version in place.

`gemini-embedding-001` produces fixed 768-dimensional document and query
vectors using the appropriate retrieval task types. PostgreSQL stores text,
vectors, section/page locations and exact source identity together. Exact
cosine search defaults to `k=5`; approximate indexing and reranking are deferred
until the small corpus shows a measured need. Section retrieval returns the
complete matching section when snippets lack necessary conditions.

Answers cite retrieved chunk IDs. The application checks the final citation
IDs and inline markers against evidence returned in that request and rechecks
that cited versions remain active. This proves citation identity and freshness;
it does not by itself prove that an answer correctly interprets every source.
Groundedness and factual quality therefore remain evaluation criteria.

## Agent and MCP

A manual bounded loop uses LangChain message/model/tool abstractions and its MCP
adapter. Gemini chooses tools from the discovered catalogue, receives results,
and either requests another tool or returns a cited answer. At most eight actual
tool executions are allowed per request, including repeated calls. The overall
60-second asynchronous timeout covers discovery, provider and tool operations.
Tool execution is sequential; a model response containing several tool requests
still consumes the same shared counter. No planner/critic team or custom graph
is needed for these two workflows.

FastMCP runs as a real subprocess over stdio. It advertises JSON schemas derived
from these typed Python functions, and the client discovers and invokes them
through MCP rather than bypassing the protocol:

| Tool | Arguments | Result |
| --- | --- | --- |
| `search_policy_documents` | `query`, optional `k` | Evidence chunks with IDs, titles, sections, snippets and source links |
| `get_policy_section` | `document_id`, `section` | Complete matching section chunks or a not-found result |
| `lookup_employee_profile` | `employee_id` | One fixed synthetic employee profile |
| `check_pto_balance` | `employee_id`, `start_date`, `end_date` | Chargeable days, balance and relevant policy flags |
| `draft_hr_email` | `employee_id`, `subject`, `body` | A mock manager-message draft; never sent |

Typical PTO sequence: clarify identity/dates, look up the employee, retrieve PTO
and calendar/approval rules, check the balance and chargeable days, then return
cited next steps. Drafting runs only when explicitly requested. Enough balance
never establishes approval.

Typical remote-work sequence: clarify employee, destination and dates, look up
the profile, retrieve remote-work and security policies, read complete sections
as needed, then explain conditions and required manager/People Operations review.
A missing jurisdiction whitelist is not evidence that a destination is allowed.
The workflows need not follow one fixed call order; evaluation checks required
evidence and outcomes.

Operational traces expose tool names, arguments, results, retrieved sources,
final-answer citation basis and escalation status. Hidden chain-of-thought is
not exposed. Missing employees, incomplete dates, unavailable services,
conflicting/missing evidence, timeouts and exhausted call budgets return explicit
clarification, escalation or failure responses.

## Authentication, sessions and secrets

Production requests require a valid Cloudflare Access JWT: RS256 signature,
issuer, application audience, expiry, issued-at time, subject and email are
validated. Unverified email headers grant no access. Missing Access configuration
fails closed. State-changing requests additionally require the exact application
Origin. A local demo mode is explicit and accepts only a loopback socket peer
and a localhost hostname; Docker-bridge or external callers do not qualify.

Chat state is scoped to the verified user subject and a canonical session UUID.
Changing synthetic employees resets active history and evidence. Reset or employee
change during an answer prevents the old-context answer from being published.
History is process-local, bounded and expires; one application worker is used.

Passwords and the model key are named file mounts outside Git and build context.
The app/ingestion process receives only the runtime database password and Gemini
key. Migration receives only the migrator password. PostgreSQL receives only its
bootstrap password; the short role-provisioning job receives the three passwords
it sets. The VM has no service account, so other containers cannot obtain a broad
VM identity from metadata.

## Evaluation and reproducibility

`evaluation/cases.json` contains 25 fixed tasks with expected evidence, tools,
outcomes and scoring rubrics: ordinary policy questions, multi-document tasks,
PTO/remote workflows, ambiguity, unknown employees, out-of-scope requests,
injection attempts and action safety. `evaluation/run.py` runs the live
application backend and writes observed results. Results must identify whether
the real provider or a deterministic test double was used.

Required reporting covers groundedness, citation accuracy, tool selection,
workflow completion, clarification/escalation, action safety and p50/p95 latency.
Compare retrieval `k=3` and `k=6` on the same representative set. Cold and warm
behavior should be labelled separately when measured; unmeasured cold-start
behavior must not be reported as zero.

CI installs pinned dependencies, provisions a disposable pgvector database,
applies migrations, runs offline/model-double tests plus real MCP discovery and
calls, and builds the Docker image. A deployment uses the existing authorized
operator through IAP and refuses to proceed unless the latest push CI run for
the exact source commit completed successfully. CI itself receives no VM-admin
credential. Application releases retain the prior image for rollback; database
migrations must remain backward-compatible with retained releases.

No evaluation score, public deployment acceptance or production-readiness claim
is implied by this design document. See observed results and `deployed.md` for
what has actually been tested.
