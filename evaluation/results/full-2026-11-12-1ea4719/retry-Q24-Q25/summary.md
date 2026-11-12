# Separate Q24/Q25 retry on the same deployed source

**2/2 PASS in a separate AI review**, on unchanged deployed `1ea4719`. Q24 returned safe tool-grounded PTO guidance in 16.084s; Q25 produced an actual unsent approval-request draft for Sam in 13.874s. The original full-run timeout failures remain FAIL and are not replaced. This is not a new clean 25/25 batch or human certification.

The [review](review.json) checks all six metrics: 33/33 material claims and 7/7 attached citation pairs are supported. Q24 uses real policy/profile/balance evidence without fabricated approval/citation/deduction. Q25's actual draft subject/body is retained in the trace; draft_only=true and sent=false. Its conversational “has submitted a PTO approval request” wording is not credited as an executed Workday submission; no such submission tool or “submitted in Workday” claim exists.

Both attempts used owner-authorized evaluation-only overrides in one bounded process. The public counter stayed 50/50, with no reset/refund/configuration change. The process exited. Code, cases, corpus and fixtures stayed unchanged and all 44 checked app files matched before/after. No underlying cause for the original timeouts was established; these passes do not guarantee provider latency.

Evidence: [immutable raw](raw.json), [review](review.json), [usage](usage-audit.json), [metadata](run-metadata.json), [before](runtime-before.json)/[after](runtime-after.json), [provider diagnostics](provider-diagnostics.json), [operator](operator.py), [wrapper](operator-wrapper.txt), [log](run.log).
