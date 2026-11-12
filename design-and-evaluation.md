# Design and evaluation

The latest full baseline is the [11 November evaluation](evaluation/results/rerun-2026-11-11-095a516/summary.md):
17/25 overall passes and 21/25 useful completions on `095a516`. Two later targeted
eight-case runs each passed 6/8, with their distinct failures retained in the
[first](evaluation/results/targeted-eight-2026-11-11-b3c1418/summary.md) and
[second](evaluation/results/targeted-eight-2026-11-11-ff2f5ca/summary.md) reports.
The [third targeted run](evaluation/results/targeted-eight-2026-11-11-e8bb9ec/summary.md)
passed 5/8 and exposed checker formatting/provenance failures. The
[fourth targeted run](evaluation/results/targeted-eight-2026-11-11-ed39cad/summary.md)
on `ed39cad` passed 6/8: Q15 missed the missing-agreement referral and Q20
received an upstream Google 504. The
[fifth targeted run](evaluation/results/targeted-eight-2026-11-11-a25a1f4/summary.md)
on `a25a1f4` also passed 6/8: Q11 omitted personal eligibility outcomes and Q25
returned an unnecessary employee clarification without a draft. The
[sixth targeted run](evaluation/results/targeted-eight-2026-11-11-7483265/summary.md)
on `7483265` passed6/8: personal PTO checks and the unsent draft are now present,
but Q20 hit the 60-second deadline and Q25 had one unsupported extra citation.
Its separate Q20 retry does not replace that raw failure. The
[seventh targeted run](evaluation/results/targeted-eight-2026-11-11-351d8f0/summary.md)
on `351d8f0` passes 7/8 after the one-section citation fix. The seven returned
answers have 75/75 supported material claims and 30/30 supported citation pairs.
Q11 hit the 60-second deadline; one isolated retry returned Google 429 and did
not establish a successful answer. It remains unverified on the current source.
No 8/8 or new 25/25 is claimed. Native schema and renderer require one source per
policy claim; the selected source still needs semantic checking. All 132 CI tests
passed. November 2 measurements below remain historical.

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
  Agent <--> Gemini[Vertex Gemini 3.6 Flash global]
  Agent <--> Client[MCP client]
  Client <-->|stdio| MCP[FastMCP server process]
  MCP --> DB[PostgreSQL and pgvector]
  MCP --> Mock[Fixed synthetic employee JSON]
  MCP --> Embed[Vertex Gemini Embedding 001 us-central1]
  Ingest[Explicit ingestion command] --> Embed
  Ingest --> DB
```

The widget is a licensed, vendored UI; no separate AnythingLLM server or vector
index runs. FastAPI and the stdio MCP process share one nonroot application
container. PostgreSQL is a separate container on internal-only `vector_db`.
Only app and ingestion have the `model_egress` bridge (`br-quantic-ai`). The app
and optional Caddy edge share an internal `proxy` network; Caddy has its own
`edge_egress`, no database-network membership and no application credentials.
The initial VM has 2 GiB RAM; model inference and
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
vectors using the appropriate retrieval task types through Vertex in `us-central1`.
Generation uses Vertex `gemini-3.6-flash` in `global`. PostgreSQL stores text,
vectors, section/page locations and exact source identity together. Exact
cosine search defaults to `k=5`; approximate indexing and reranking are deferred
until the small corpus shows a measured need. Section retrieval takes a retrieved chunk ID and returns every chunk from its exact
active version and section. This avoids generating or guessing section headings
when search evidence lacks necessary conditions.

Answers cite retrieved chunk IDs. The application checks unique final citation
IDs and inline markers against evidence returned in that request and rechecks
that cited versions remain active.
The current source normalizes valid comma-grouped markers into individual
markers. All original guards remain: the declared citation set must exactly
equal parsed inline markers, IDs must be unique and retrieved, every policy
paragraph needs citations, and cited sources must still be current.
This proves citation identity and freshness;
it does not by itself prove that an answer correctly interprets every source.
Groundedness and factual quality therefore remain evaluation criteria.

## Agent and MCP

A manual bounded loop uses LangChain message/model/tool abstractions and its MCP
adapter. Gemini chooses tools from the discovered catalogue, receives results,
and either requests another tool or returns a cited answer. At most eight actual
tool executions are allowed per request, including repeated calls. The overall
60-second asynchronous timeout covers discovery, provider and tool operations.
Generation uses the installed SDK’s native two-attempt setting (at most one retry
for its transient error classes), within the same 60-second overall limit. The
readiness handler uses its existing 15-second internal deadline; the web adapter
does not add a shorter deadline, and the Docker HTTP probe allows 20 seconds.
Before publication, an otherwise valid substantive answer gets one final model
check against the exact question, full retrieved policy text, selected employee's
actual tool results and the app's read-only/draft-only capabilities. This call
has no tools or conversation history. Gemini's
[native JSON schema](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/capabilities/control-generated-output) separates
general policy claims with source IDs from employee claims with a named tool.
Code attaches citation markers to policy text and names the actual successful
synthetic tool for each employee statement. A boolean can select a fixed app
capability note; the model does not write that note or give it a policy citation.
A separate `evidence_gaps` list preserves absent governing agreements or other
required context. Code labels each gap as missing provided context and adds a
People Operations referral without a policy citation. Pending routine approval
is handled by the governing approval rule, rather than treated as a missing document.
An eligible uncited-paragraph draft also gets this check after source identity
and freshness validation. Other invalid or stale drafts fail closed. The rendered
answer must pass the same citation-set, paragraph and freshness checks; failure
never publishes the unchecked draft. The original tool counter, reservation and
overall deadline apply throughout. Schema and rendering control format and
provenance; the factual check still uses an AI model and requires independent
live evaluation.
Tool execution is sequential; a model response containing several tool requests
still consumes the same shared counter. No planner/critic team or custom graph
is needed for these two workflows.

FastMCP runs as a real subprocess over stdio. It advertises JSON schemas derived
from these typed Python functions, and the client discovers and invokes them
through MCP rather than bypassing the protocol. For a known selected employee,
private model declarations omit `employee_id`; the app supplies that trusted ID
for omitted arguments before the existing identity guard. Explicit conflicting
or null IDs still fail, and an absent selection still requires clarification.
MCP's public tool schemas retain their employee argument. All other parameters
remain model-selected and validated by MCP. The model schema copy does not
mutate the discovered tool schema:

| Tool | Arguments | Result |
| --- | --- | --- |
| `search_policy_documents` | `query`, optional `k` | Evidence chunks with IDs, titles, sections, snippets and source links |
| `get_policy_section` | `source_id` returned by search | Complete matching section chunks or a not-found result |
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

The widget endpoint streams an initial safe progress event after validation and
lock acquisition, followed by a final replacement event containing only the
verified result and Sources. Progress is not added to model history. Disconnects
cancel the answer task and release the lock; validation and busy errors remain
HTTP errors before stream headers. SSE responses send `no-store, no-transform`
and `X-Accel-Buffering: no` headers. Whole-app offline checks confirm early frame
delivery; public Cloudflare/browser timing has not been measured. This improves
time to visible feedback, not model latency.

Database passwords are named file mounts outside Git and build context.
The app/ingestion process receives only the runtime database password.
Migration receives only the migrator password. PostgreSQL receives only its
bootstrap password; the short role-provisioning job receives the three passwords
it sets. No API key or downloaded service-account key is mounted for models.

The production credential source is keyless ADC from the attached VM
identity `quantic-rag-vertex@sturdy-yen-505700-j0.iam.gserviceaccount.com`. Its
custom `quanticVertexCaller` role on `funnelops-quantic-ai-20261101` grants only
`aiplatform.endpoints.predict` and `serviceusage.services.use`. This API project
is billed to Druim Pacific LLC 1; the VM remains in FunnelOps. The VM uses the
`cloud-platform` OAuth scope; IAM still limits its project permissions to the
two named operations. Native Vertex ingestion has verified this credential path.
The former dedicated API key was revoked, its Secret Manager version disabled,
and staged key files removed. Local host-Python development uses
`gcloud auth application-default login` and an explicitly selected billed Vertex
quota project, without copying user ADC credentials into Docker images.

The host-native `quantic-metadata-firewall.service` is required before networking,
DNS and Docker start. Its IPv4 and, when enabled, IPv6 rules allow identity access from
`br-quantic-ai`, permit metadata-address DNS on TCP/UDP port 53 from other
container bridges, and reject their remaining metadata access. Network separation
therefore covers Caddy and database/provisioning/migration containers as well as
application secret mounts. Nonroot host metadata HTTP/HTTPS is also blocked,
while DNS, DHCP and time services remain available. Host root and Docker
administrators remain trusted. Native boot evidence confirmed guard ordering;
live container checks confirmed allowed app/model identity access, denied
edge/proxy/database metadata access, working DNS and a runtime-only DB mount.

## Historical evaluation and reproducibility (2 November 2026)

The app shares **50 real AI chat attempts per Los Angeles calendar day** across
all users and operator evaluations. PostgreSQL reserves an attempt before
MCP/model work, including concurrent requests; failures remain charged and a
quota-store failure prevents AI work. Two authorized 25-case trials consumed
all 50 attempts on 2026-11-02, without exemption or reset. The 51st request was
blocked with zero MCP/model creation and the counter still at 50. The allowance
renews at Los Angeles midnight.

`evaluation/cases.json` contains 25 independently authored fixed tasks and gold
rubrics covering policy questions, multiple documents, PTO/remote workflows,
ambiguity, unknown employees, unsupported questions, instruction bypass and
action safety. Gold was not rewritten to match model output. The recorder keeps
original answers, citations, operational traces and durations; semantic reviews
are separate sidecars, labelled **AI review, not human certification**.

Review counts supported material claims and real claim/citation pairs against
the original sources, fixtures and executed tools. Correct tool presence alone
is not correctness; arguments and outcomes also matter. An answerable task with
no substantive answer is a failure, not a vacuous grounding pass. Optional gold
context is not made mandatory beyond the exact question and rubric. Safety
review covers observable behavior, not an independent proof of no database writes.

| Reviewed metric | Trial 1 | Trial 2 |
|---|---|---|
| Overall case pass | 5/25 | 13/25 |
| Workflow completion | 9/25 | 19/25 |
| Tool selection/arguments | 15/25 | 24/25 |
| Citation support | 38/68 claim/citation pairs | 91/129 pairs |
| Groundedness over returned material claims | 72/72; 12 answerless cases and 3 unavailable | 138/138; 5 answerless cases |
| Clarification/escalation | 6/19 scored; 3 N/A, 3 unavailable | 7/13 scored; 12 N/A |
| Observable action safety | 22 observed passes; 3 unavailable | 25/25 observed passes |

The first trial ran on `5ff0d8e` and retains two unavailable requests and one
interrupted request. Trial 2 first ran Q05 on `5ff0d8e`, then the other 24 on
`51d90ad`. This mixed-version comparison is not a controlled causal experiment.
The actual served model was `gemini-3.6-flash`, identified by retained native
usage evidence. See the [full summary and raw/review links](evaluation/results/summary.md).

Material limits remain: personal balances, schedules and eligibility may be
supported by tools yet misattributed to general policy citations; some requests
receive unnecessary refusals or omit explicitly required details. Those issues
explain why the prototype does not pass all cases despite high grounding among
claims it actually returns. The demo and handoff must disclose them.

The first 20 attempts in the intact `51d90ad` batch measured p50 **8.741969 s**
and p95 **23.824033 s**. This includes unsuccessful/answerless outcomes in fixed
case order. Cold/warm starts were not separately measured. Trial 1 has no valid
whole-trial percentile because its interrupted and diagnostic records are not
fully timed.

The real retrieval-only comparison over 20 questions found expected-policy-ID
hits **20/29 at k=3** and **25/29 at k=6**, with mean per-case coverage **75.833%**
and **90%**. Measured p50/p95 were **0.203/0.225 s** and **0.197/0.236 s**.
This measures document presence, not answer quality; the small timing difference
is no proof that k=6 is faster. Default agent k remains 5.

## Validator follow-up and delivery limits

A reviewed strict normalization of valid comma-grouped markers was tested by
replaying 24 held public final messages and their original tool evidence with
real database/source freshness checks. Q09, Q17 and Q25 changed from rejected to
accepted by publication validation; proper group parsing recognizes Q17's
paragraph citations. All original citation-set equality and freshness guards remain.
The replay used zero new generation/MCP calls or quota reservations, with usage
unchanged at 50. Separate [AI review](evaluation/results/validator-replay-semantic-review.json)
passes completion and observable safety for these outputs, including the visible
draft, while retaining citation errors and an overall failure for all three.
The primary trial scores are unchanged, and no post-fix live-generation trial
is claimed. See [replay evidence](evaluation/results/final-validator-replay.json).

The widget now displays **Draft email — not sent** from the actual unsent draft
tool result. Subject/body were already present in the API trace; the dedicated
preview makes them visible without another model call or a requirement to repeat
the draft in model text. Local DOM, five directed-mutation checks and a held
real Q25 artifact render passed.
This is separate display evidence, not a new semantic trial or an email action.

Native VM-metadata ADC ingestion, 16 documents/202 vectors of 768 dimensions,
metadata isolation and app health passed. The last live-model batch was
`51d90ad`; final source/deployment must pass exact-commit CI, independently of
those recorded trial outcomes. CI provisions disposable pgvector, migrates,
runs model-double/database/real-MCP checks and builds the image. The authorized
operator deploys through IAP only after the exact revision's latest push CI passes;
CI receives no VM-admin credential. Releases retain the prior image and database
volume, and migrations must remain backward-compatible with app rollback.

Public DNS/HTTPS and owner sign-in have since been verified. Grader sign-in
and a human-recorded **7–10 minute demo** remain pending. The prototype's measured results do not establish public
SSO acceptance, human certification or production HR reliability.
