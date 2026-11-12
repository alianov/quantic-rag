# Allowly Review: final evidence check

This review covers the follow-up to the two retained 6/8 targeted runs. Q15
added an incorrect accrual-wait claim; Q24 invented a Workday process for
balance changes. The final model check now receives the full retrieved policy
text, exact question and selected employee's actual tool results. It replaces
the formatting-only correction. It has no tools, no conversation history and
no access to evaluation gold answers.

The source base is `ff2f5caa754d50c338382b686223b2517c08aac7`.
[The manifest](source-manifest.json), [complete patch](source.patch) and
[input hashes and contract classification](inputs-and-contracts.json) identify
the reviewed state. Temporary paths in the receipts name the original review
workspace; the retained hashes identify its exact inputs.

The [first QA pass](qa-v1.json) found three material regression-test gaps.
One [test-only correction](test-correction.patch) added stale-uncited rejection,
truthful employee/capability packet data and actual balance/draft results.
Product source and architecture documents stayed unchanged in this correction.
The [parent proof](parent-regression-proof.json) confirms all 43 Agent checks
pass clean and the four representative broken variants fail. Logs and mutant
diffs are in [regression-proofs](regression-proofs).

The [inverse and Ponytail review](inverse-and-ponytail.json) found no retained
code blocker. Its actual installed-SDK probe confirms the unbound checker has
no tool definitions. The checker still uses an AI model; independent live
semantic review is required after deployment. Tests do not establish good HR
answers by themselves.

The five MCP tools, employee binding, citation identity/freshness, one normal
reservation, eight tool executions, original 60-second deadline and public
50-message daily cap remain. Any owner-authorized evaluation exception is
limited to a separate one-shot operator process with a per-case audit. It does
not change the public process or reset/refund the database counter.

No Allowly engine, receipt, SDK, registry or version contract changed. The
Allowly workspace contract linter is not applicable to this separate project.
Quantic's generic trace consumers and documentation were checked; the final
accepted draft is labelled `draft_validation` and carries no candidate text.
Exact-commit CI with the disposable database/MCP must pass before deployment.

Final source verdict: **PASS**. [QA](qa.json) detected publication61/61,
packet38/38 and shared-limit/cancellation4/4 unique behavioral mutations,
with no real survivor. Fourteen raw watchdog outcomes also failed separate
linked assertion checks; no timeout-only outcome is counted as a kill.
See the [coordinator verdict](allowly-review.json). Live acceptance remains
pending until a new deployed eight-case run is independently graded.
