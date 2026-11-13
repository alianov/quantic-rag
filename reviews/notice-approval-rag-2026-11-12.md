# Calculator arithmetic and RAG policy assessment

Final scoped source review: **PASS**, against base `d5f5738`. Live comparison
evidence is in the matching evaluation results directory. Exact-commit CI and
deployed-source verification remain separate release gates.

The calculator no longer supplies notice thresholds, notice pass/fail, required
manager approval or approval status. Its actual business-day notice count and
all PTO arithmetic remain unchanged. Its description, neutral note and policy
reference no longer supply the removed section-5 rules. Existing section-2/3/9
flags were deliberately retained within the user's requested scope.

The existing final checker may extract applicable notice/approval terms with a
quote and source ID. The renderer requires a retrieved source, normalized quote
membership, normative wording and relevant units/terms before publishing an
assessment. The notice threshold must occur in its supported quote and is
compared with actual calculator notice. Cross-references, unsupported numbers
and missing terms produce UNKNOWN. Required approval stays UNCONFIRMED because
the app has no approval records. Quotes enter the normal citation/freshness
validation before presentation; the two headings are added afterward so actual
tool arithmetic is not presented as a policy citation.

A successful selected-employee calculator result remains visible with UNKNOWN
requirements even after a refusal, invalid model answer, timeout, limit or
unavailable result. Original statuses/referrals stay intact. Error, incomplete
or mismatched-employee tool results cannot supply calculator facts. Model
retellings of the calculator cannot reintroduce the removed policy rules.

The implementation passed 63 agent, 11 calculator and 20 web tests and JavaScript
checks. The coordinator strengthened five focused checks after independent
review identified nine weak guard oracles; existing assertions were preserved.
The final matrix detects all 24 deliberately broken variants:

| Boundary | Detected | Real-gap survivors |
|---|---:|---:|
| Calculator output/note contract | 4 | 0 |
| Unchanged calculation | 2 | 0 |
| Retrieved rule provenance | 8 | 0 |
| Requirements assessment | 3 | 0 |
| Failure fallback | 2 | 0 |
| Selected calculator provenance | 5 | 0 |

Both controls passed, with no harness/watchdog errors or excluded
equivalent/cosmetic/proven-impossible candidates. These are directed checks, not
an exhaustive mutation score. V1 survivor evidence remains in the operator's
review artifacts. No remaining scoped defect was established.

The quote and number guards are conservative checks for this English corpus,
not a formal natural-language policy engine. Semantic applicability remains an
LLM judgment; the focused live answers were reviewed against their actual
source sections. No claim is made that six passages always improves answers,
that execution automatically constitutes a semantic pass, or that the full
25-case set has been rerun on this change.

There is no new tool, dependency, policy configuration copy, schema migration or
deployment service. Standalone Quantic consumers were updated together; Allowly
receipt/SDK contracts are unaffected. Secret boundaries and the public cap stay
unchanged, and the repository remains private.
