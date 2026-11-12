# Allowly Review: deterministic citation and record formatting

The [third targeted run](../../evaluation/results/targeted-eight-2026-11-11-e8bb9ec/summary.md)
passed 5/8. Q11 lost employee-record attribution, Q20 lost its answer to an
uncited paragraph, and Q24 attached company-policy evidence to an app limit.
That raw run and its independent AI reviews remain unchanged.

This patch keeps one evidence-check call and requests a native JSON schema
from the original unbound client. It separates policy claims, named record
claims and a boolean app-limits note. Code attaches policy CID markers, names
the actual successful selected-employee tool, and writes the fixed capability
note. The existing final citation identity, paragraph, length and freshness
validator still runs. Bad raw tool calls never enter the renderer.

The base is `e8bb9ecf16788a86c84994aedd40883e3a992492`.
The [manifest](source-manifest.json) contains all 217 input hashes and the
[patch](source.patch) captures the final feature state. Source paths in retained
receipts refer to the original temporary workspace. [Contract/reuse proof](contract-and-reuse-proof.json)
records exact unchanged function bodies and the unchanged public API consumers.
No Allowly engine, receipt, registry, SDK version or other Allowly consumer
changed; its workspace contract linter is not applicable to Quantic.

The [first QA report](qa-v1.json) found missing test coverage. One
[test-only correction](test-correction.patch) added guard-isolating malformed
inputs and valid recovery sequences. Product source, schema, SDK test and docs
stayed unchanged. The [parent proof](parent-regression-proof.json) shows all
51 final Agent tests pass, while nine representative known-broken variants fail
an explicit assertion. Logs and diffs are in [regression-proofs](regression-proofs).

The [inverse/Ponytail review](inverse-and-ponytail.json) found no retained code
blocker. A [reachability proof](reachable-trace-proof.json) and an
[actual FastMCP argument probe](mcp-argument-probe.json) exclude a fake trace
state that the application cannot construct. Externally supplied malformed
result objects remain tested as boundary defenses.

The [offline full suite](offline-tests-v1.log) passed 113 tests with six unchanged
DB-gated skips. The final affected Agent checks pass; exact-commit CI must run
the full database/MCP checks before deployment. Native schema controls format;
the AI still selects/classifies claim text. Independent live semantic grading
of all eight cases remains necessary.

Final source verdict: **PASS**. [QA](qa.json) detected claims67/67,
provenance51/51, native binding/publication15/15 and shared limits4/4.
No material gap remains. The [coordinator receipt](allowly-review.json) records
source integrity acceptance; live semantic quality remains pending.
