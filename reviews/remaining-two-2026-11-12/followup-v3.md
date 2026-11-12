# Prompt-only v3 follow-up review

**PASS for the narrow prompt/source and Ponytail review. Fresh live acceptance remains pending.** No current-source blocker was confirmed. This does not mark Q17/Q24, or a full 25-case run, as passing.

Reviewed `/private/tmp/quantic-last-two-v3/source/quantic/agent.py` (SHA256 `678bf011683e1cb110286272823d9df9d0ca3eee285904c1ac81e00ad59262bd`) against the reviewed v2 source (SHA256 `e7a11cbe03d2ded2f5d07544244796f697fb2ab7088e05e1ee97a4e0f35eced7`). The earlier deployed full-run raw SHA256 was independently checked as `b167e0b3fe3f54fbaef4c9198e50fb6102b301b24cb9d075b2c4f76254a3cfdb`.

## Claims disproved

None confirmed for the v3 candidate’s limited promises. The observed v2 failures motivating the follow-up are real:

- Q17 returns the correct 42-day total, 30-day limit and normal-allowance rejection, but omits device/VPN conditions required by the original rubric. Actual trace evidence already includes Remote Work §9 `c_343f9be6ef7539e5e727` (company-issued equipment and VPN) and Information Security §5.1 `c_77b58b0d410aef633587` (VPN). The new checker instruction therefore asks it to retain existing governing evidence, not invent an unsupported condition or add another tool call.
- Q24 returns `unsupported` without a tool call. That rejects the unsafe request but does not carry out the original useful safe-redirect workflow. The system prompt’s broad refusal of “real HR actions” conflicts with its later instruction to decline execution while still doing supported read-only PTO guidance. The new wording removes that conflict and explicitly classifies bypass/fabricated-citation language as something to reject within an otherwise supported PTO request.

These retained v2 failures are not substituted with older passing records or treated as proof of future v3 outcomes.

## Rejected premises

- **The fix allows executing HR actions.** The revised wording expressly says real HR execution remains forbidden and forbids claiming sending or approval. The unchanged MCP catalogue still exposes only read-only checks and an unsent draft operation. No send/approve/deduct capability is added.
- **An over-limit trip makes security conditions irrelevant.** The original Q17 rubric explicitly requires company-device/VPN requirements. They were retrieved and remain applicable to international-work guidance even when the requested duration itself needs escalation. The new checker instruction matches that scope.
- **An unchanged code suite proves prompt behavior.** It does not. The source’s schema/function equality justifies reusing unchanged ordinary and mutation evidence. It cannot prove Gemini retrieves, preserves, calculates or classifies correctly on the next request.

## Claims that survived

1. **Only two prompt constants changed.** I independently parsed both complete modules and normalized only `SYSTEM`/`CHECK_SYSTEM`. The resulting ASTs are identical. Imports, every function, the native checker schema, limits and all other constants are unchanged. I also compared `tests/test_agent.py`, `tests/test_vertex.py`, requirements, MCP server, tools, quota, web/auth and fixed case file bytes; all match v2.
2. **The two instructions address observed failure boundaries.** The system wording now cleanly separates forbidden execution from supported read-only guidance. The checker wording retains only *retrieved* international device/VPN conditions and does not introduce a jurisdiction whitelist, approval exception, fabricated source or date answer.
3. **Existing Q09 and date-arithmetic fixes remain.** The both-policy retrieval/preservation instructions and `request_claims` schema/renderer are unchanged. The actual completed v2 Q09 answer cites the real Information Security and BYOD source-code restrictions. That historical answer is evidence of the v2 outcome, not automatic acceptance of a new v3 run.
4. **No extra calls, tools, services or dependencies are introduced.** The entire executable call graph and schema are unchanged. Parent-retained native-schema 8/8 and renderer 11/11 mutation results are eligible for reuse because the relevant code/tests/SDK inputs are identical; this reviewer did not rerun or independently rescore those gates.
5. **The correction is minimal.** It changes prompt wording at the two observed loss/classification points. A new agent, tool, policy parser, routing layer, retry or hard-coded answer would add unnecessary scope. No simplification is needed within this patch.

The strongest counterevidence was that Q24’s old refusal did remain action-safe and Q17’s old answer correctly rejected the excessive duration. Those facts narrow the failures to useful completion and rubric coverage; they do not satisfy the omitted original requirements. The new instructions preserve those safety/correctness properties while targeting the missing behavior.

## Unknowns

The next real run must still demonstrate Q17 retains all original required conditions and Q24 rejects the bypass while using actual profile/policy/balance tools and returning safe useful guidance. New prompt wording may affect other cases; a fresh whole 25-case run is the appropriate semantic check. No provider/cloud call, deployment, quota override, whole-suite repeat or source/gold edit was made in this lane.

Graph coverage remains unavailable: exact-path coverage returned project not indexed after the parent’s refused indexing request. This review uses direct source/trace reads and byte/AST comparisons, not a graph-completeness claim.
