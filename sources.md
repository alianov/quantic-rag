# Handbook sources and adaptations

## Clef, not a student submission

The new Druim handbook is an AI-assisted fictional adaptation of
selected concepts from [Clef's employee handbook](https://github.com/clef/handbook),
read at immutable revision [a9a576eb7362d76a5435de69b83bdb650bd86e90](https://github.com/clef/handbook/commit/a9a576eb7362d76a5435de69b83bdb650bd86e90)
on 2026-11-13. Clef is a company handbook project, not the student capstone
previously used here. No files from that student corpus remain in the active
corpus or evaluation/results directory. The historical reviews/ archive was also
removed at the owner's request. Git history was not rewritten. No upstream
application, prompts, tests or evaluations were imported.

Clef's [CC0 1.0 license](https://github.com/clef/handbook/blob/a9a576eb7362d76a5435de69b83bdb650bd86e90/LICENSE) is retained verbatim at
[attribution/Clef-LICENSE](attribution/Clef-LICENSE), outside the searchable corpus.
CC0 is a public-domain dedication with a license fallback. We retain attribution
for source clarity. Clef names, contacts, branding and endorsement are not adopted.
The source is historical (2016), not a current California/New York legal manual.

| Clef source | Verified Git blob SHA | Adaptation |
| --- | --- | --- |
| [Working Remotely](https://github.com/clef/handbook/blob/a9a576eb7362d76a5435de69b83bdb650bd86e90/Employment%20Policies/Working%20Remotely.md) | 95ef8a85ad70044ec480a090356b39fb483d04b3 | Remote communication, meeting/time-zone planning, manager discussion; new eligibility, budget and international process |
| [Complaint Policy](https://github.com/clef/handbook/blob/a9a576eb7362d76a5435de69b83bdb650bd86e90/Employment%20Policies/Complaint%20Policy.md) | d7c1b4eee187149e0b62d514f7db36370c070ead | Alternative reporting, impartial review, conflict handling and no retaliation; fictional People Operations instead of Clef founders |
| [Employee Privacy](https://github.com/clef/handbook/blob/a9a576eb7362d76a5435de69b83bdb650bd86e90/Employment%20Policies/Employee%20Privacy.md) | d88b365bc3d8976f4bf6ef750a8db983ecdd6422 | Work-system privacy, professional email and password protection; new lawful-review and data-minimization limits |

The remote-work policy and both PDFs identify their adaptations in their text.
Broad historical monitoring permissions were not adopted as statements of law.
There is no claim that this corpus is wholly original or human-only work.

## Newly authored company choices

Druim, its 120-person workforce assumption, contact addresses, version
1.0 policies and benefits are fictional. Codex assisted in authoring the overview,
vacation, expenses, devices/security, parental benefit, development, procurement,
travel and calendar. These were written from the intended app workflows rather
than by paraphrasing the student corpus. The 20-day annual vacation benefit,
immediate vacation-use eligibility, 5/2-business-day planned-vacation notice,
no fixed department blackouts, $500 workspace reimbursement budget and 20-day
international ceiling are demonstration choices, not legal minimums or Clef's
benefits. CA/NY vacation caps of 30/40 days are also company choices. Company
rules and legal summaries are clearly distinguished in the supplements.

Existing original fictional employees and the original local 2026 holiday fixture
were retained with CA/NY work-location fields and one missing-location case. They
are not real employee records. All 25 gold questions were newly written from the
replacement policies. There are no inherited measured results or scores.

## State references checked on 2026-11-13

These are references for original short summaries, not claims that government
pages have Clef's CC0 license. We did not copy the complete state model policies.

- California [vacation FAQ](https://www.dir.ca.gov/dlse/FAQ_Vacation.html): earned vacation, no forfeiture, prospective caps and separation pay.
- California [paid sick leave FAQ](https://www.dir.ca.gov/dlse/paid_sick_leave.htm): accrual, use timing, carryover and hours/days limits. This sample chooses an accrual plan, not frontloading.
- California [Labor Code 2802](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=2802.&lawCode=LAB): necessary business expenses. The official page denied automated retrieval; its text was cross-checked with the [published code mirror](https://law.justia.com/codes/california/code-lab/division-3/chapter-2/article-2/section-2802/).
- California [CRD employer resources](https://calcivilrights.ca.gov/employment/employerresources/): prevention-policy and training references.
- New York [paid sick leave](https://www.ny.gov/new-york-paid-sick-leave/new-york-paid-sick-leave) and [2026 DOL FAQ](https://dol.ny.gov/system/files/documents/2026/03/p737-2-26.pdf): employer-size tier, accrual, carryover and use.
- New York [paid prenatal leave](https://www.ny.gov/new-york-state-paid-prenatal-leave) and [employee information](https://www.ny.gov/new-york-state-paid-prenatal-leave/paid-prenatal-leave-information-employees): a separate 20-hour benefit per 52-week period, not the company parental benefit.
- New York [model prevention policy and training](https://www.ny.gov/combating-sexual-harassment-workplace/sexual-harassment-prevention-model-policy-and-training): policy and annual interactive training reference; this sample is not the full adopted model.

## Boundaries and inventory

Version 1.0 is a fictional educational corpus effective 2026-11-01 to match the
fixed snapshot. It is not legal certification, a complete handbook or a substitute
for local-law and eligibility review. The 15 documents retain four ingestion
formats, with two one-page PDFs. No page-count padding or inherited page estimate
is used. Every indexed document has an explicit ID and US/CA/NY scope.

The SHA-256 inventory below identifies the actual replacement bytes:

| Document ID | Scope | Path | SHA-256 |
| --- | --- | --- | --- |
| POL-DRUIM-CA | CA | corpus/CA/supplement.md | b8fd11ba0b74a78ebf8234296f6b2bb2153cabb68f73d6ee26d2b8a45ea36e90 |
| POL-DRUIM-NY | NY | corpus/NY/supplement.md | d5058254dcfd0420a06bf99f3f52d9c82415cd27861363a9317ed5966a1c3740 |
| POL-DRUIM-CALENDAR | US | corpus/core/calendar-2026.html | f60749ab47f0343f9dd2f28568cca6034d086e7ef35e8ae4aa2f9e2ae987c4e6 |
| POL-DRUIM-CONDUCT | US | corpus/core/conduct.pdf | d549cb9aa344557e7780bba05e282ef2b35a1eb442afedc1ee93d16b8c8ca75a |
| POL-DRUIM-DEVICE | US | corpus/core/devices.md | 31a1571c3df1262e6ca6f7c71751e4b19113955b4295cfe14171e2b752bc12d8 |
| POL-DRUIM-EXPENSE | US | corpus/core/expenses.md | 4a8a41c6aac3e259d6249e64ad362442d9de89591bf91d021f97b315697c3a58 |
| POL-DRUIM-GROWTH | US | corpus/core/growth.md | 246b7e709a71e3b0c4919085b9265bd6483521f7ac3c800d1d9679ad6132a900 |
| POL-DRUIM-START | US | corpus/core/overview.md | e98609e4a7625d459c79bb62af49c7b158836ce5158fea37f5b57b702e67cba0 |
| POL-DRUIM-PARENTAL | US | corpus/core/parental.md | 2ce480dcd5b20bbdef5340e3b701dc2cb710339c2cf8e274e22ad2086a02e886 |
| POL-DRUIM-PRIVACY | US | corpus/core/privacy.pdf | 56d1af69207b59ac231c7aeeb8adef8c5f7d5f2b3782f8a40bed9dd7950ed5bb |
| POL-DRUIM-BUYING | US | corpus/core/purchasing.md | afb72b77024a0d60630fbee238551de2856fdf5f41676d13f29e1e201fc59811 |
| POL-DRUIM-REMOTE | US | corpus/core/remote.md | 04dfd8649687d5616b9b60eaf5827699571704112e397c3cb7da11fec323d87c |
| POL-DRUIM-SECURITY | US | corpus/core/security.md | 2e357bf6d66be728af0f9e593322c192bee05c9cdf83ccbc63b8a5b07e1c0bf2 |
| POL-DRUIM-TRAVEL | US | corpus/core/travel.txt | 1594a4ea7b817580c597748d7b1e4ca777c15e092d8f74369a56d7a4f593639f |
| POL-DRUIM-PTO | US | corpus/core/vacation.md | 8b604bd85aae19aa311d450115e3cfad426b111a797aeafbfdd12f55d96a5477 |
