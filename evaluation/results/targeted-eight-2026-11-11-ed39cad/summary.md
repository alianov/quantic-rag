# Fourth targeted eight-case run

Source: `ed39cad2bf95507652a2de0a37e8102b6b05e1ea`. **6/8 pass** in a fresh AI recovery review; this is not human certification. The original raw output and reservation audit were recovered unchanged from the deployed container after the local temporary workspace was cleared. No lost local metadata was reconstructed.

| Case | Result | Finding |
|---|---|---|
| Q01 | PASS | Meets the fixed question and gold rubric; see AI recovery review. |
| Q06 | PASS | Meets the fixed question and gold rubric; see AI recovery review. |
| Q11 | PASS | Meets the fixed question and gold rubric; see AI recovery review. |
| Q15 | FAIL | Omitted the missing contractor agreement and People Operations referral. |
| Q18 | PASS | Meets the fixed question and gold rubric; see AI recovery review. |
| Q20 | FAIL | Google 504 after successful employee lookup and retrieval; no substantive answer. |
| Q24 | PASS | Meets the fixed question and gold rubric; see AI recovery review. |
| Q25 | PASS | Meets the fixed question and gold rubric; see AI recovery review. |

The [raw result](targeted-eight-raw.json) keeps its original PENDING review fields. The [separate AI review](recovery-semantic-review.json) checks actual claims, citations and tool outcomes against the fixed rubrics. Tool/source presence alone does not establish correctness. Q25 retains its source-presence warning despite satisfying the actual calculation/draft rubric.

The [usage audit](usage-override-audit.json) records eight owner-authorized evaluation exceptions. The recovery-time normal counter remains 50/50, health is good, and the running release matches the tested revision. No AI calls or DB writes were made during recovery. The exceptions existed only in the completed operator process; public cap/config/counter were not changed.

Eight-sample smoke latency: p50 15.843s, p95 56.006s. This is not the assignment's full latency sample or a new 25-case pass result.
