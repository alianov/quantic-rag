# Runtime prompt context

Source: [`quantic/agent.py`, `answer()`](../quantic/agent.py) and [`quantic/web.py`, `comparison_prompt()`](../quantic/web.py).

## Selected employee

Appended to the system prompt. Braces mark Python expressions replaced at runtime. `jurisdiction` is the selected employee's recorded work state, or `US` when no employee is found. An unsupported work state returns clarification before a model call.

```text
Selected employee: {employee_id or 'none'}. Work-state scope: {jurisdiction}. Use only that employee ID.
```

## Conversation and tools

The generation request includes up to eight prior history entries, each limited to 2,000 characters, followed by the current trimmed user question. Tool results are JSON tool messages. Tool descriptions are exported in [tools.md](tools.md); schemas remain in the source.

## Controlled PTO comparison

The selected employee must be `E003`; the passage count must be 3 or 6. The application starts fresh history and replaces the question with `PTO_COMPARISON_QUERY`:

```text
As of 2026-11-01, check my planned vacation from 2026-11-23 through 2026-11-27 inclusive.
```

The UI sends this marker, where `{k}` is 3 or 6:

```text
PTO comparison · {k} passages

As of 2026-11-01, check my planned vacation from 2026-11-23 through 2026-11-27 inclusive.
```

The following instruction is appended to the system prompt after retrieval:

```text
Controlled PTO comparison: the supplied policy passages have already been retrieved. Use only the supplied policy evidence; no further policy retrieval is available. Use employee tools for personal facts. Explain missing policy context rather than inventing a rule.
```

A human message then contains `{"retrieved_policy_evidence": sources}` serialized as JSON. Only employee tools remain available.

## Answer-check evidence packet

The checker receives [answer-check.md](answer-check.md) as its system message and the following packet serialized as JSON as its human message. This source expression shows the dynamic fields without exporting live requests or records:

```python
{'question': question.strip(), 'selected_employee': employee_id, 'user_request_context': [item['content'][:2000] for item in (history or [])[-8:] if isinstance(item, dict) and item.get('role') == 'user' and isinstance(item.get('content'), str)], 'candidate': {key: candidate[key] for key in ('status', 'answer', 'citations')}, 'sources': list(evidence.values()), 'employee_tool_results': employee_results, 'app_capabilities': {'read_only': True, 'draft_only': True, 'send': False, 'approve': False, 'change_balance': False}}
```
