# Final answer repair review

The first 25-attempt baseline is preserved in `evaluation/results/`. Independent
AI review passed 5/25 cases overall. Twelve requests retrieved evidence but lost
their answer at final validation; two earlier requests were unavailable and one
was interrupted. Groundedness over returned claims must not hide absent answers.

The installed Gemini SDK concatenates public text blocks without a separator.
The app inserted newlines, which corrupts JSON split inside a quoted string or
escape. Two regression cases fail on that old join and pass after its one-line
correction. This establishes a parser defect, not the cause of every baseline
failure: rejected raw final messages were not captured in the baseline.

Prompt instructions now state the existing unique-ID and paragraph constraints,
separate tool-derived personal facts from policy rules, require the selected
profile before personal work, and prohibit guessed section labels. A request for
both a message and a real HR action gets an approval-request draft while the real
action is refused. Missing employee/dates still require clarification first.

Validation failures now retain only four fixed reason codes, through the existing
evaluation trace filter. No generated text or provider credential is included.
All citation identity, paragraph and current-source checks remain in place.
The 50/day shared meter, eight-tool ceiling and 60-second deadline are unchanged.

All 36 focused agent/Vertex checks passed. Tests cover the broken join, safe
reason codes, recorder retention, citations and source freshness. Independent
inverse review retained no source issue after the draft condition was clarified.
No dependency, model, database schema or public endpoint was added by this fix.
CI and live acceptance for the remaining 24 second-trial cases are the next gates.
The first scheduled second-trial case, Q05, already passed on the original build
and remains recorded as that build; no attempt is repeated or refunded.
