# Model-facing tool descriptions

Source: [`quantic/mcp_server.py`](../quantic/mcp_server.py). These descriptions accompany the function schemas bound in `model_tools()`. For a selected employee, the server removes `employee_id` from employee-tool schemas and `jurisdiction` from policy-tool schemas, then supplies those values itself.

## search_policy_documents

```text
Search the core handbook plus CA or NY supplement. US returns core only. State rules override core on the same topic.
```

## get_policy_section

```text
Read the complete section containing a source ID returned by policy search. Copy its id exactly; never guess headings.
```

## lookup_employee_profile

```text
Read one selected synthetic employee's role, work schedule, manager and remote-work facts.
```

## check_pto_balance

```text
Compare PTO against exact inclusive ISO dates, excluding scheduled nonwork days and company holidays.

Returns balance/date calculations, service days and actual business days of notice.
Eligibility, notice, approval and leave-type rules come from retrieved policy text, not this calculator.
Never approves leave or changes balances.
```

## draft_hr_email

```text
Return a mock manager-message draft only when explicitly requested. Never sends or changes HR data.
```
