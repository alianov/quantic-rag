# Synthetic HR fixtures

All ten records are original fictional examples authored for this project. They
do not describe real employees. IDs, relationships, schedules, current ratings,
remote arrangements and balances are deliberately fixed for repeatable tests.

`employees.json` is a JSON list. `employee_id` is the stable key; `manager_id`
references another fixture or is null for the executive. `work_days` uses Python
weekday numbers: Monday is 0 and Sunday is 6. Balances are remaining scheduled
work days as of **2026-11-01**, without future automatic accrual or real writes.
They are illustrative snapshots rather than values reconstructed from a leave
ledger. A request wholly in the past requires clarification instead of a fresh
approval. Later projections must not assume the snapshot is a live balance.

`holidays.json` maps ISO dates to holiday names. It applies only to the U.S.
demo employees in 2026 and matches synthetic policy **POL-HR-004-2026** exactly.
The imported 2025 calendar is retained unchanged as historical source material.
The 2026 supplement takes precedence for 2026 U.S. date calculations.

| Fixture | Purpose |
|---|---|
| E003 Maya Ellis | Established eligible employee, 12 remaining PTO days |
| E004 Leo Arden | One remaining day; Engineering quarter-end blackout applies |
| E005 Priya Wren | Part-time; Monday/Wednesday/Friday, 24 hours per week |
| E006 Noah Reed | Contractor; PTO policy excludes contractors; contract not supplied |
| E007 Iris Sol | New hire on 2026-10-12; 90-day PTO waiting period not complete |
| E008 Owen Marsh | Facilities role requires presence; remote-work exclusion |
| E009 Lina Rowan | Rating below Meets Expectations; no manager remote approval |
| E010 Sam Kestrel | Fully remote hire, existing manager remote approval |

`manager_remote_approval` records approval of the existing work arrangement.
It does not approve a new location, international travel, leave, or any new
request. `hired_as_remote` records the policy's six-month eligibility exception.
A null performance rating means evidence is missing, not an automatic pass.
No fixture grants People Operations/Legal approval for international work.

No benefits elections, accrued-leave ledger, international holiday calendar,
tax-jurisdiction whitelist, or real HR system is supplied. Missing facts must
lead to a qualification, clarification, or escalation rather than invention.
