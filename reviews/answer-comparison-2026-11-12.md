# Generated-answer comparison and folded Tool run

Scoped final source review: **PASS**, against base `18364ba`. Exact-commit CI
and deployed provider checks remain separate release gates. This change does
not rerun or regrade the existing 25-case evaluation.

Both PTO buttons now generate their answer through the existing chat, using the
same canonical Q11 question, selected Maya, model configuration and empty model
history. The comparison preloads exactly three or six unique passages through
one real MCP policy search. Its fixed evidence is supplied to the model and final
checker. Further policy search and section expansion are unavailable in this
mode. Employee tools, current-source/citation validation and the normal final
checker remain active. The preload counts toward eight tool executions, and the
whole operation retains its 60-second deadline and normal daily reservation.
Ordinary chat and the 25-case selector retain their existing behavior.

Answers and Sources stay in the chat history. Each new response folds the
below-chat Tool run, including clarification, limits, timeouts, unavailable and
unsupported responses without actual tool calls. Polling an unchanged response
leaves a manually opened run available for inspection. Draft tool previews are
inside that folded section. Empty/reset conversations hide the section.

The vendored widget had a stale event-listener closure that could discard an
earlier button-generated question and answer. Its only bundle change updates
the existing effect dependency to current chat history. The actual vendored
function runs in the JavaScript regression harness: the old bundle loses the
first reply and fails; the patch retains both replies and one listener. Bundle
hashes and the preserved license are documented in the widget README.

## Checks and correction

The implementation passed 59 agent tests, 20 web tests, eight authentication
tests and JavaScript checks. After independent review, the coordinator made one
correction round: moved the draft preview inside the folded section, separated
retrieved/candidate/checked test wording, and added an outer timing assertion to
the configured-deadline check. Existing output, cancellation and history
assertions were preserved. Focused checks pass on the corrected source.

The first independent frozen review identified two weak test oracles: a copied
source could look identical to the scripted answer, and a widened timeout still
eventually returned timeout. The final tests fail on both known-broken variants.
They also fail when the draft preview is moved outside the folded section.

Final independent disposable-copy checks detected all 27 directed mutations:

| Boundary | Detected | Real-gap survivors |
|---|---:|---:|
| Trusted comparison context | 7 | 0 |
| Retrieval count and tool-call bounds | 6 | 0 |
| Citation/current-evidence validation | 3 | 0 |
| Folded results and draft containment | 5 | 0 |
| UI dispatch | 2 | 0 |
| Widget chat history | 1 | 0 |
| Model-output provenance | 1 | 0 |
| Deadline | 1 | 0 |
| Quota | 1 | 0 |

Both unmodified controls passed; no harness errors, watchdog outcomes or excluded
equivalent/cosmetic mutations occurred. This is a directed known-broken matrix,
not an exhaustive mutation score. No remaining scoped defect was established.

The review rejected claims that six passages must improve an answer, that a
completed answer automatically passes a semantic evaluation, or that comparison
generation bypasses the public chat cap. Live development verification may use
the owner's previously authorized process-only allowance; it does not alter the
public worker or persistent daily counter.

This standalone Quantic change affects no Allowly receipts, SDKs or cross-repo
contracts. No dependency, database migration, secret boundary or deployment
infrastructure changed. The repository remains private. Browser sign-in and
pixel-level browser behavior are outside the local harness checks.
