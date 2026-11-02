# Sources and adaptations

Imported from [AmalieBerg / Northwind Policy RAG](https://github.com/AmalieBerg/AI-Engineering-Retrival-Augmented-Generation-Policies) at immutable commit [`866cf3a7f188e0419674e75861cfed43ed91d81d`](https://github.com/AmalieBerg/AI-Engineering-Retrival-Augmented-Generation-Policies/commit/866cf3a7f188e0419674e75861cfed43ed91d81d). Source retrieval: 2026-11-01. Only the 15 files below were imported; upstream application code, tests, prompts and evaluations were not imported.

The upstream [README license section](https://github.com/AmalieBerg/AI-Engineering-Retrival-Augmented-Generation-Policies/blob/866cf3a7f188e0419674e75861cfed43ed91d81d/README.md#license) states: "Source code: MIT. Corpus documents: original work, free to use and modify." The [corpus manifest](https://github.com/AmalieBerg/AI-Engineering-Retrival-Augmented-Generation-Policies/blob/866cf3a7f188e0419674e75861cfed43ed91d81d/docs/corpus-manifest.md) identifies fictional Northwind Technologies and describes the corpus as original project content that may be freely modified, extended or replaced. We rely on that explicit corpus permission; we do not represent the corpus as a separately verified standard MIT-licensed dataset. Retain this attribution with copies.

## Unchanged upstream policy files

| Policy ID | Path | SHA-256 |
|---|---|---|
| POL-HR-004 | `corpus/html/holiday-schedule.html` | `1c58f4d02db8b11a832e678e64647ef1dc652fb20256e13a1e9ce51c8fccf1c4` |
| POL-IT-001 | `corpus/html/it-acceptable-use-policy.html` | `00da9b23e8375e6b62424258ebe94a66e667438986cedbaebc0c31f59a2e1f00` |
| POL-IT-003 | `corpus/md/byod-policy.md` | `03ec3dec84057921e44dae62f5e25edb88b1ee612f97ad70de319f5cc92cc7e2` |
| POL-FIN-001 | `corpus/md/expense-reimbursement-policy.md` | `4c88ed0e58bdb37323631a67938a935c30b5737f59743a21159961426b2b5079` |
| POL-SEC-002 | `corpus/md/incident-response-policy.md` | `e2c530a87255b0297b922b74c8ff497608d960f410710d5306c8e09f0f753be1` |
| POL-SEC-001 | `corpus/md/information-security-policy.md` | `af11c0d37960274bb63665e4b5587048592ceb746abe1716f6a9323b406504c2` |
| POL-HR-003 | `corpus/md/parental-leave-policy.md` | `e1926497eee2e657bf250513f46e5e9640aad393dbea3308cb12c331019da35d` |
| POL-FIN-002 | `corpus/md/procurement-policy.md` | `61b3f4548836df7a8272bb8d6a4755425947b211689dc0f9a76072a246a355f7` |
| POL-HR-001 | `corpus/md/pto-vacation-policy.md` | `69d96cdc5112177096752b9a030bf93b4eaa9a5f7124fd686e75ae59bcb9b065` |
| POL-HR-002 | `corpus/md/remote-work-policy.md` | `884be9fd01108d1a235aa373cc2e23110b3c34bc9c485c1d6f7acce1aa798380` |
| POL-HR-006 | `corpus/pdf/anti-harassment-policy.pdf` | `7ffb091cf18681e77e2dc92acee3bc10f9b205a7f38f88a775696a93a9e35056` |
| POL-LEG-001 | `corpus/pdf/code-of-conduct.pdf` | `2a5469586e012022dd9241bd01586500980a7cd566a9dfd47a0835cbd5e146bc` |
| POL-LEG-003 | `corpus/pdf/data-privacy-policy.pdf` | `30325a582a1a483849d8e93903385127c2fd6159c71ddd2e9449925eb25650b8` |
| POL-FIN-003 | `corpus/txt/business-travel-policy.txt` | `624caedf7a82191f87eae00ee8aea53cfb458e374403951b2db6c6b9e7ed59ec` |
| POL-HR-005 | `corpus/txt/performance-review-process.txt` | `c67fce16cf033de1b7afbf83b3b62a1215579e224f6467b25470be6a03ffd2ba` |

The original manifest reports approximately **37 pages** across 15 documents (8 Markdown, 2 HTML, 2 TXT, 3 PDF). We verified all 15 files and the format counts; the three PDFs have **12 physical pages** in total (four each). Markdown, HTML and TXT have no intrinsic physical-page count, so the 37-page total remains an upstream estimate, not our independent pagination measurement. We do not stretch or pad documents to claim additional pages.

## Original local additions

- `corpus/txt/holiday-schedule-2026-demo.txt` (POL-HR-004-2026) is a clearly labelled synthetic 2026 U.S. calendar and fixture convention. It takes precedence over the unchanged 2025 calendar only for 2026 U.S. date calculations. It does not claim to be a legal or government holiday calendar. There are **16 source documents** after this addition, in all four formats.
- `mock_data/employees.json` and `mock_data/holidays.json` are new fixed synthetic fixtures, not copied from another organization or the upstream application. All employees have U.S. employment records; balances are illustrative snapshots as of 2026-11-01. See `mock_data/README.md` for exact conventions and missing data.
- `evaluation/cases.json` contains 25 independently authored tasks, expected evidence and scoring rubrics based on the imported policies and fixed fixtures. It contains no measured results and does not reuse the upstream evaluation set.

## Evidence limits

The 2025 effective dates and policy wording remain as authored. Treat them as fictional company rules for this demonstration, not proof of current law, external rates, real contacts or real Northwind services. Some policies reference documents or systems outside this 15-document corpus (for example on-call, relocation and insider-trading policies). The app must not invent their contents. The corpus has no tax-favorable-jurisdiction whitelist, international-trip approval record, current benefits elections, or live Workday/Concur connection. Existing remote-arrangement approval does not grant approval for a new international trip.

The 2026 calendar and employee schedules support repeatable business-day/PTO examples; they do not supply a full annual accrual ledger. Exact source titles, policy IDs and locations should accompany citations.
