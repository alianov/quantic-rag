# Allowly Review: missing context and streaming

**PASS for the frozen source delta**, based on `ed39cad`. Live acceptance still
requires the requested eight-case run. The prior 6/8 raw run is preserved in
`evaluation/results/targeted-eight-2026-11-11-ed39cad`.

The existing checker now names absent governing agreements/context in a separate
string list. Code adds a People Operations referral without attaching a policy
citation. There is no new model call. The AnythingLLM endpoint sends a safe
initial chunk, then replaces it with the verified answer and Sources. It does
not stream unchecked model text or reduce final model latency. Tool traces stay
available. Preheader errors, private caching rules, session context and
cancellation cleanup remain enforced.

The [manifest](source-manifest.json) records all273frozen input hashes and the
[source patch](source.patch) captures tracked changes. Exact source fallback was
used because graph indexing refused the repository outside its configured roots.
Only documentation precision changed in v2. The two later correction rounds
strengthened tests, with no runtime changes. No old assertion was loosened.

The [QA report](qa-evidence/qa-report.json) detects schema7/7, gap validation9/9,
preheader input/identity4/4, handshake6/6, publication/privacy/context46/46 and
cancellation7/7. All distinct boundaries exceed80%, with no material survivor.
Four cosmetic, four equivalent and one local cleanup candidate are excluded;
six unchanged leaves are outside scope. One invalid-syntax generator artifact is
excluded; an import failure is not behavioral detection. Both initial watchdog outcomes were
rechecked with direct project-test failures; none counts as a kill by timeout.
Prior137mutation results remain historical rather than being counted again.

Parent proofs separately show clean tests pass and11known-broken variants fail:
[schema](schema-regression-proofs/proof.json) and
[cancellation/cache](web-regression-proofs/proof.json).
The [inverse/Ponytail receipt](inverse-evidence/inverse-and-ponytail.json) retains
the concrete preliminary two-request/reset race and its corrected reproduction.
Parent [reset proof](parent-reset-proof.json) and [whole-app stream proof](whole-app-stream-proof.json)
independently pass. The latter uses a blocked fake answer with zero providers;
public Cloudflare/browser first-frame timing remains unmeasured.

The [full offline gate](offline-tests-v1.log) has123passes and six unchanged DB
skips. Final strengthened checks pass; exact-commit CI must run realDB/MCP,
infra, UI and image checks before deployment. The [contract proof](contract-and-reuse-proof.json)
shows unchanged safety/usage/storage helpers. No Allowly contract consumer was
changed, so the Allowly workspace contract linter is not applicable.

The model still chooses and interprets claims. This source verdict does not
establish live8/8, a new25/25result, provider availability or human certification.
Temporary review paths in receipts map to the retained subdirectories here.
The inverse preliminary full-repository copy was excluded; its relevant web
source is retained as `inverse-evidence/preliminary-web.py`.
