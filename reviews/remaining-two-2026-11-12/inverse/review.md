# Q09/Q17 inverse and Ponytail review

Reviewed frozen source `/private/tmp/quantic-last-two-v1/source` against base `cdc0674`. Manifest SHA256: `7836fc066e723c44df5ca6c6f440ee597f30069ad1e8a9fa46f98c402214b468`. All 938 manifest files matched before and after this read-only review.

## Claims disproved

None confirmed within the two-case source scope. No product, test, corpus, gold, secret, deployment or Git state was changed by this reviewer. No cloud/provider call was made. The parent-owned ordinary suite was not repeated.

## Rejected premises

- **Schema proves semantic accuracy.** Active `design-and-evaluation.md` explicitly says schema/rendering control format and provenance while factual checking remains AI-based and requires independent live evaluation. This review does not claim that the new string field proves arithmetic, that every inferred conclusion is true, or that the renderer enforces all natural-language content categories.
- **Prompt text guarantees two-policy retrieval.** The fixed Q09 rubric requires both BYOD and Security. The production change instructs the tool-calling model to retrieve/cite both and instructs the checker to preserve both when retrieved; it does not add a hard-coded document selector. A successful live answer must still demonstrate this behavior.
- **A good offline script makes Q09/Q17 passing live cases.** The discriminating script tests preservation, provenance formatting and guards with a scripted model, not new Gemini behavior. Both live verdicts remain for the coordinator to obtain.

## Claims that survived

1. **Request-derived arithmetic can survive the final check without false tool attribution.** `quantic/agent.py:95` assigns date arithmetic and request-versus-limit conclusions to `request_claims`; `:125` exposes the required string-array field; `:262` renders it as “Based on the requested dates”. A direct and full-answer-path probe preserved the exact 42-calendar-day calculation, the 12-day exceedance and the conclusion that the usual allowance cannot cover all six weeks. `lookup_employee_profile` was not falsely named as the calculation source. The governing 30-day company rule retained its own policy citation. The independent stdlib date calculation confirmed 42 days.
2. **The new field keeps format and non-substantive-output guards.** `quantic/agent.py:225` requires the field; `:229` requires a list; `:263` applies the existing nonempty/plain-text/no-marker normalizer. Seven malformed payload classes plus the missing field were rejected. `:233` rejects request claims mixed into clarification or unsupported output; both cases were reproduced. A wrong-selected-employee record remained rejected when a valid request claim accompanied it.
3. **Q09’s requested evidence now has explicit instructions at both stages.** `quantic/agent.py:29` requires both BYOD and Information Security retrieval/citations and rejects treating Remote Work as a substitute. `:100` tells the checker to preserve the two governing restriction citations. Original BYOD §4 prohibits personal-device source-code access; Information Security §4.2 repeats that prohibition and references BYOD. VPN does not override either. These sources and Q09’s rubric were read directly.
4. **Q17 now has an explicit calculation/comparison instruction and a place to keep the result.** `quantic/agent.py:47` requests inclusive calendar days plus an explicit normal-allowance decision; the checker repeats this at `:95`. Original Remote Work §8 establishes the 30-calendar-day annual cap and advance People Operations/Legal approval. The frozen question’s inclusive dates are 42 days in 2026. §9 retains company-device/VPN conditions. No case-specific dates or numerical answers were inserted into production code.
5. **No extra model call, tool or dependency is introduced by this fix.** AST comparison against the base found `render_checked` is the only changed function body; `answer`, `model_client`, MCP discovery, employee binding, final citation validation and health are unchanged. The full-path probe observed two tool-bound model responses followed by exactly the existing one unbound check, with one requested search and no other tool invocations. Requirements, public MCP server, tools, quota, web/auth and widget files are byte-identical to the base.
6. **Minimality holds.** One private claim category and the existing normalizer/renderer preserve a required kind of answer that did not belong in a tool-derived record or a policy rule. No new dependency, service, planner, helper hierarchy, data parser or MCP tool is needed. The limited code change is coherent with the two reported failures.

The strongest attempted counterexamples were malformed request lists, injected policy markers, request text carried by non-ok statuses and a wrong-selected-employee record combined with otherwise valid request math. Existing/new guards rejected each. These observations support the structural claims above; they do not withdraw the remaining live semantic unknowns.

## Unknowns

- Fresh Gemini Q09 must actually retrieve and cite both governing restrictions; fresh Q17 must calculate and retain 42 days, compare 30 days, retain the requested policy/approval/security context and avoid approval or jurisdiction invention.
- The model may still miscalculate or put inappropriate prose in a permitted string field. That is an existing stated semantic-review limit, not a disproved claim of formal enforcement. The new prompt and schema do not turn it into a deterministic calculator.
- No broader full-app regression, public authentication, deployment, latency, provider availability or quota-override claim is made by this lane.

## Verdict

**PASS for the narrow source/inverse/minimality review; live two-case acceptance remains INCOMPLETE in this lane.** No confirmed source blocker or required simplification was found. The coordinator must use retained live answers and source-specific semantic grading before claiming the two cases are fixed.

Evidence: `static-proof.json`, `probe.py`, `probe-results.json`. Graph indexing was refused for the parent’s repository path, and this reviewer’s exact-path coverage requests returned project-not-indexed. Direct original source reads and AST/byte comparisons were used; no graph completeness claim is made.

## Test-only v2 reuse

The coordinator’s v2 manifest `0be95684d7595296605ceb3d9a90159354d328f5998cb0d3c864055506fe7eba` was independently verified. Only `tests/test_agent.py` and `tests/test_vertex.py` differ from v1; all application source is byte-identical. The reviewed test diff adds two-claim preservation, empty/non-list rejection cases and explicit native required-field/shape assertions. No ordinary suite or runtime review was repeated here. The structural verdict is reused; actual prompt compliance and live Q09/Q17 acceptance remain unverified by this lane.
