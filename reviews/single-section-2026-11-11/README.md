# Allowly review: one source per checked policy claim

**PASS for frozen v2 source based on `7483265`.** Live semantic acceptance still
requires the authorized fresh eight-case run. The original6/8run and separate
Q20retry remain preserved in `evaluation/results/targeted-eight-2026-11-11-7483265`.

Each private checked policy claim now has exactly one supporting source ID.
The native JSON schema and renderer require that cardinality; multiple/duplicate
IDs fail closed before truncation or deduplication. Claims using different
sections are split, with final cross-claim citation deduplication retained.
This prevents extra topical references from padding a claim, but the model can
still choose a source that does not support its text. Only real semantic review
can establish that. No new model call, retry, tool, dependency or service exists.

The [v2manifest](source-manifest-v2.json) verifies714frozen inputs. Independent
[inverse/Ponytail review](inverse-evidence/inverse-and-ponytail.json) verifies
native request shape, split claims, forged-ID rejection and unchanged critical
source. The [QA report](qa-evidence/qa-report.json) detects6/6schema and8/8runtime
variants with zero final material survivors, invalid candidates or watchdogs.
Prior mutation scores remain historical and are not added again.

One test-only correction round restored the positive A,B,A repetition lost when
the old multi-ID fixture was narrowed. Without it, removing final cross-claim
deduplication survived tests and broke valid useful answers. The negative matrix
also gained an empty list to check the private minimum explicitly. No runtime
changed during the correction, and no required safety assertion was loosened.
The [patch](test-correction.patch), v1reports and failed variants remain retained.

Parent [known-mutant proofs](parent-regression-proofs/proof.json) and
[correction proofs](correction-parent-proofs/proof.json) pass clean cases and
fail eight known-broken variants. The [v2offline gate](offline-tests-v2.log) has
126passes and six DB skips(132checks); exact-commit CI must run realDB/MCP,
infra, UI and image checks before deployment. The private checker consumer was
validated with the installed native SDK; public API, five MCP tools, employee
selection, eight-call/60s limits,50/day usage, auth and SSE remain unchanged.
No Allowly consumer changed, so its workspace contract linter is not applicable.

Graph indexing/coverage remain unavailable outside configured roots; source
fallback is recorded. The evaluator calls the agent directly and cannot prove
public Cloudflare/browser first-frame timing. This review is AI code/test
acceptance, not live8/8, full25/25or human certification.
