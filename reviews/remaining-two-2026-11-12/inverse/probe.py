import asyncio
from copy import deepcopy
from datetime import date
import json
from unittest.mock import AsyncMock, patch

from langchain_core.messages import AIMessage
from quantic import agent
from test_agent import AgentTests, CID, SOURCE, ScriptedModel, call, checked_claims


async def main():
    counts = {"invalid_request_payloads_rejected": 0, "mixed_non_ok_rejected": 0}
    policy = {"text": "International work has a 30-calendar-day annual ceiling, subject to approval.", "source_ids": [CID]}
    days = (date(2026, 12, 27) - date(2026, 11, 16)).days + 1
    assert days == 42
    text = f"2026-11-16 through 2026-12-27 inclusive is {days} calendar days, exceeding 30 days by 12; the usual allowance cannot cover all six weeks."
    base = agent.final_payload(checked_claims([policy], requests=[text]))
    result = agent.final_payload(agent.render_checked(AIMessage(content=json.dumps(base)), [], None))
    assert result["answer"] == policy["text"] + f" [{CID}]\nBased on the requested dates: {text}"
    assert result["citations"] == [CID]
    assert "According to lookup_employee_profile" not in result["answer"]
    for request in [None, {}, "not-a-list", [None], [True], [" "], [f"invented [{CID}]"]]:
        invalid = {**base, "request_claims": request}
        assert agent.final_payload(agent.render_checked(AIMessage(content=json.dumps(invalid)), [], None)) == {}
        counts["invalid_request_payloads_rejected"] += 1
    missing = {k: v for k, v in base.items() if k != "request_claims"}
    assert agent.final_payload(agent.render_checked(AIMessage(content=json.dumps(missing)), [], None)) == {}
    counts["missing_required_field_rejected"] = True
    for status in ["clarification", "unsupported"]:
        mixed = agent.final_payload(checked_claims([], status=status, answer="Which dates?", requests=[text]))
        assert agent.final_payload(agent.render_checked(AIMessage(content=json.dumps(mixed)), [], None)) == {}
        counts["mixed_non_ok_rejected"] += 1
    wrong_record = deepcopy(base)
    wrong_record["record_claims"] = [{"text": "The employee has 12 days.", "tool_name": "lookup_employee_profile"}]
    trace = [{"type": "tool_call", "name": "lookup_employee_profile", "arguments": {"employee_id": "E004"}, "result": {"employee": {"employee_id": "E004"}}}]
    assert agent.final_payload(agent.render_checked(AIMessage(content=json.dumps(wrong_record)), trace, "E003")) == {}
    counts["wrong_selected_employee_still_rejected"] = True
    schema = agent.CHECK_SCHEMA
    assert "request_claims" in schema["required"]
    assert schema["properties"]["request_claims"] == {"type": "array", "items": {"type": "string"}}
    tester = AgentTests()
    source = dict(SOURCE, document_id="POL-HR-002", text=policy["text"])
    tools, context = tester.fake_tools({"search_policy_documents": {"sources": [source]}})
    question = "Can the usual allowance cover 2026-11-16 through 2026-12-27 inclusive?"
    candidate = {"status": "ok", "answer": policy["text"] + f" [{CID}]", "citations": [CID]}
    model = ScriptedModel([
        AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "international annual ceiling"})]),
        AIMessage(content=json.dumps(candidate)),
    ], checks=[AIMessage(content=json.dumps(base))])
    with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
        final = await agent.answer(question, None, model=model)
    assert final["status"] == "ok"
    assert final["answer"] == result["answer"]
    assert len(model.bound_seen) == 2 and len(model.check_seen) == 1
    assert len(model.check_seen[0]) == 2
    packet = json.loads(model.check_seen[0][1].content)
    assert packet["question"] == question and packet["employee_tool_results"] == []
    assert len([event for event in final["trace"] if event.get("type") == "tool_call"]) == 1
    tools["search_policy_documents"].ainvoke.assert_awaited_once_with({"query": "international annual ceiling"})
    for name, tool in tools.items():
        if name != "search_policy_documents":
            tool.ainvoke.assert_not_awaited()
    assert current.await_count == 2
    counts.update({"full_path_preserves_request_math": True, "bound_model_responses": 2,
                   "existing_unbound_checks": 1, "tool_calls": 1,
                   "new_model_or_tool_calls_added_by_renderer": 0,
                   "native_request_schema_valid": True})
    print(json.dumps(counts, indent=2))


asyncio.run(main())
