import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, call as mock_call, patch

from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage, ToolMessage

from evaluation.run import operational_response
from quantic import agent, tools as hr_tools

CID = "c_" + "a" * 20
SOURCE = dict(id=CID, document_id="POL-DRUIM-PTO", title="PTO", section="3. PTO", text="Manager approval is required.", snippet="Manager approval is required.", page_start=None, page_end=None, source_path="core/vacation.md", url="/api/policies/POL-DRUIM-PTO")


def call(name, arguments=None, number="1"):
    return {"name": name, "args": arguments or {}, "id": number, "type": "tool_call"}


def checked_claims(policies, records=(), app_limits=False, *, status="ok", answer="", gaps=(), requests=(), pto=None, missing=()):
    payload = {"status": status, "policy_claims": list(policies),
                                         "record_claims": list(records), "request_claims": list(requests), "evidence_gaps": list(gaps),
                                         "include_app_limits": app_limits, "answer": answer,
                                         "missing_request_details": list(missing)}
    if pto is not None:
        payload["pto_assessment"] = pto
    return AIMessage(content=json.dumps(payload))


class ScriptedModel:
    def __init__(self, messages, checks=()):
        self.messages = iter(messages)
        self.checks = iter(checks)
        self.seen = []
        self.bound_seen = []
        self.check_seen = []
        self.check_bindings = []
        self.tool_bindings = []
        self.generation_options = []

    def bind_tools(self, tools):
        self.tool_bindings.append(tools)
        return SimpleNamespace(ainvoke=self.bound_invoke)

    def bind(self, **kwargs):
        self.check_bindings.append(kwargs)
        return SimpleNamespace(ainvoke=self.ainvoke)

    async def invoke_reply(self, messages, replies, seen):
        self.seen.append(list(messages))
        seen.append(list(messages))
        value = next(replies)
        return await value() if callable(value) else value

    async def bound_invoke(self, messages, **kwargs):
        self.generation_options.append(kwargs)
        return await self.invoke_reply(messages, self.messages, self.bound_seen)

    async def ainvoke(self, messages):
        return await self.invoke_reply(messages, self.checks, self.check_seen)


class AgentTests(unittest.IsolatedAsyncioTestCase):
    async def test_live_draft_stream_merges_tools_and_keeps_thoughts_private(self):
        ready, release = asyncio.Event(), asyncio.Event()
        previews = []
        model = ScriptedModel([], checks=[checked_claims([
            {"text": "Manager approval is required.", "source_ids": [CID]},
        ])])
        rounds = 0

        async def stream(messages, **kwargs):
            nonlocal rounds
            self.assertEqual(kwargs, {"max_output_tokens": 900})
            rounds += 1
            if rounds == 1:
                yield AIMessageChunk(content="", tool_call_chunks=[{
                    "name": "search_policy_documents", "args": '{"query":', "id": "lookup", "index": 0,
                }])
                yield AIMessageChunk(content="", tool_call_chunks=[{
                    "name": None, "args": '"PTO"}', "id": None, "index": 0,
                }])
                return
            self.assertIsInstance(messages[-1], ToolMessage)
            yield AIMessageChunk(content=[{"type": "thinking", "thinking": "PRIVATE THOUGHT"}])
            yield AIMessageChunk(content=[{"type": "text", "text": '{"status":"ok","answer":"Draft '}])
            await release.wait()
            yield AIMessageChunk(content=[{"type": "text", "text": f'answer [{CID}]","citations":["{CID}"]}}'}])

        def preview(text):
            previews.append(text)
            ready.set()

        model.bind_tools = lambda tools: SimpleNamespace(astream=stream)
        tools, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)):
            task = asyncio.create_task(agent.answer("Read the PTO policy", None, model=model, on_draft=preview))
            try:
                await asyncio.wait_for(ready.wait(), 1)
                self.assertFalse(task.done(), "Draft text must arrive before generation completes")
                self.assertEqual(previews, ["Draft "])
                tools["search_policy_documents"].ainvoke.assert_awaited_once_with({"query": "PTO"})
                release.set()
                result = await task
                self.assertEqual(result["status"], "ok")
                self.assertIn("Manager approval is required.", result["answer"])
                self.assertNotIn("Draft answer", result["answer"])
                self.assertNotIn("PRIVATE", json.dumps(previews))
                self.assertEqual(len(model.check_seen), 1)
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    async def test_cancelled_model_stream_closes_the_provider_iterator(self):
        ready, closed = asyncio.Event(), asyncio.Event()

        async def stream(*args, **kwargs):
            try:
                yield AIMessageChunk(content='{"status":"clarification","answer":"Which dates?')
                await asyncio.Future()
            finally:
                closed.set()

        task = asyncio.create_task(agent.draft_message(
            SimpleNamespace(astream=stream), [], lambda text: ready.set()))
        await asyncio.wait_for(ready.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(closed.is_set())

    def fake_tools(self, values):
        parameters = {"search_policy_documents": ("query",), "get_policy_section": ("source_id",),
                      "lookup_employee_profile": ("employee_id",),
                      "check_pto_balance": ("employee_id", "start_date", "end_date"),
                      "draft_hr_email": ("employee_id", "subject", "body")}
        tools = {name: SimpleNamespace(name=name, description=name, ainvoke=AsyncMock(), args_schema={
            "type": "object", "properties": {key: {"type": "string"} for key in parameters[name]},
            "required": list(parameters[name]),
        }) for name in agent.TOOL_NAMES}
        for name, value in values.items():
            tools[name].ainvoke.return_value = value

        @asynccontextmanager
        async def opened():
            yield tools

        return tools, patch.object(agent, "mcp_tools", opened)

    async def test_pto_three_and_six_keep_math_but_only_normative_rag_terms_establish_requirements(self):
        corpus = Path(__file__).resolve().parents[1] / "corpus"
        from quantic.ingest import pages
        calendar = pages(corpus / "core/calendar-2026.html")[0][1].split("2. Scope")[1].strip()
        requesting = (corpus / "core/vacation.md").read_text().split("## 2. Planning and manager review")[1].split("## 3. Charging scheduled time")[0].strip()
        notice_quote = requesting.split(" Manager approval")[0]
        approval_quote = "Manager approval is required before planned vacation is taken."
        rule_id = "c_" + "b" * 20
        with patch.dict(os.environ, {"DEMO_AS_OF": "2026-11-01"}):
            balance = hr_tools.check_pto_balance("E003", "2026-11-23", "2026-11-27")
            profile = hr_tools.lookup_employee_profile("E003")
        for k in (3, 6):
            with self.subTest(k=k):
                calendar_source = dict(SOURCE, document_id="POL-DRUIM-CALENDAR", title="Holiday calendar",
                                       section="4. Business days", text=calendar, snippet=calendar[:500])
                sources = [calendar_source, dict(calendar_source, id="c_" + "1" * 20), dict(calendar_source, id="c_" + "2" * 20)]
                if k == 6:
                    sources += [dict(SOURCE, id=rule_id, text=requesting, snippet=requesting[:500], section="5. Requesting PTO"),
                                dict(calendar_source, id="c_" + "3" * 20), dict(calendar_source, id="c_" + "4" * 20)]
                tools, context = self.fake_tools({"search_policy_documents": {"sources": sources},
                    "lookup_employee_profile": profile, "check_pto_balance": balance})
                # Deliberately offer a calendar cross-reference as the rule at k=3: it must be rejected.
                assessment = {"notice": {"required_business_days": 2, "source_id": rule_id if k == 6 else CID,
                                         "quote": notice_quote if k == 6 else calendar},
                              "approval": {"requirement": "required", "source_id": rule_id if k == 6 else CID,
                                           "quote": approval_quote if k == 6 else calendar}}
                text = "Scheduled company holidays do not consume PTO."
                model = ScriptedModel([
                    AIMessage(content="", tool_calls=[call("lookup_employee_profile")]),
                    AIMessage(content="", tool_calls=[call("check_pto_balance", {"start_date": "2026-11-23", "end_date": "2026-11-27"}, "2")]),
                    AIMessage(content=json.dumps({"status": "ok", "answer": f"{text} [{CID}]", "citations": [CID]})),
                ], checks=[checked_claims([{"text": text, "source_ids": [CID]}], pto=assessment)])
                with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)) as fresh:
                    result = await agent.answer(agent.PTO_COMPARISON_QUERY, "E003", model=model, retrieval_k=k)
                self.assertEqual(result["status"], "ok")
                self.assertIn("**Calculator result**", result["answer"])
                self.assertIn("3 chargeable PTO days, 12 available, 9 projected remaining", result["answer"])
                self.assertIn("Actual advance notice: 14 business days", result["answer"])
                self.assertIn("**Company requirements**", result["answer"])
                assessment_trace = next(event for event in result["trace"] if event["type"] == "pto_assessment")
                if k == 3:
                    self.assertIn("Notice: UNKNOWN", result["answer"])
                    self.assertIn("Manager-approval requirement: UNKNOWN", result["answer"])
                    self.assertEqual(assessment_trace["notice"]["status"], "UNKNOWN")
                    self.assertNotIn("required_business_days", assessment_trace["notice"])
                else:
                    self.assertIn("Notice: MET. Required notice: 2 business days", result["answer"])
                    self.assertIn("Manager approval: REQUIRED", result["answer"])
                    self.assertIn("UNCONFIRMED", result["answer"])
                    self.assertEqual(assessment_trace["notice"]["required_business_days"], 2)
                    self.assertEqual(assessment_trace["notice"]["quote"], " ".join(notice_quote.split()))
                    self.assertEqual(assessment_trace["approval"]["status"], "REQUIRED_UNCONFIRMED")
                    self.assertIn(rule_id, [source["id"] for source in result["citations"]])
                    self.assertIn(rule_id, fresh.await_args_list[-1].args[0], "Assessment citations must pass freshness validation")
                self.assertNotIn("all requirements are met", result["answer"].lower())
                self.assertNotEqual(result["answer"], calendar)
                tools["search_policy_documents"].ainvoke.assert_awaited_once_with({"query": agent.PTO_COMPARISON_QUERY, "k": k, "jurisdiction": "CA"})
                tools["get_policy_section"].ainvoke.assert_not_awaited()

    async def test_notice_threshold_is_extracted_from_rag_not_memorized_and_unsupported_terms_stay_unknown(self):
        with patch.dict(os.environ, {"DEMO_AS_OF": "2026-11-01"}):
            balance = hr_tools.check_pto_balance("E003", "2026-11-23", "2026-11-27")
        quote = "PTO requests must be submitted at least 21 business days in advance for absences of 3 or more consecutive days."
        source = dict(SOURCE, text=quote)
        assessment = {"notice": {"required_business_days": 21, "source_id": CID, "quote": quote}}
        sections = agent.pto_sections(assessment, balance, {CID: source})
        self.assertIn("Notice: NOT MET. Required notice: 21 business days", sections["requirements"])
        self.assertIn("14 business days of actual notice", sections["requirements"])
        self.assertIn("3 chargeable PTO days, 12 available, 9 projected remaining", sections["calculator"])
        for unsupported in ({**assessment["notice"], "required_business_days": 10},
                            {**assessment["notice"], "source_id": "c_" + "f" * 20},
                            {**assessment["notice"], "quote": "Employees must request PTO 21 business days before departure."},
                            {**assessment["notice"], "quote": "PTO must be requested 10 business days in advance."}):
            sections = agent.pto_sections({"notice": unsupported}, balance, {CID: source})
            self.assertEqual(sections["assessment"]["notice"]["status"], "UNKNOWN")
            self.assertEqual(sections["quotes"], [])
            self.assertIn("3 chargeable PTO days, 12 available, 9 projected remaining", sections["calculator"])

    def test_pto_assessment_rejects_calendar_units_negated_approval_and_unspecified_approver(self):
        with patch.dict(os.environ, {"DEMO_AS_OF": "2026-11-01"}):
            balance = hr_tools.check_pto_balance("E003", "2026-11-23", "2026-11-27")
        for kind, quote, fields in (
            ("notice", "PTO requests must be submitted 21 calendar days in advance.", {"required_business_days": 21}),
            ("approval", "Manager approval is not required for PTO requests.", {"requirement": "required"}),
            ("approval", "PTO approval is required for all leave requests.", {"requirement": "required"}),
        ):
            with self.subTest(kind=kind, quote=quote):
                source = dict(SOURCE, text=quote)
                assessment = {kind: {**fields, "source_id": CID, "quote": quote}}
                sections = agent.pto_sections(assessment, balance, {CID: source})
                self.assertEqual(sections["assessment"][kind]["status"], "UNKNOWN")
                self.assertEqual(sections["quotes"], [])

    def test_pto_fallback_keeps_all_non_ok_statuses_and_rejects_unverified_calculator_records(self):
        with patch.dict(os.environ, {"DEMO_AS_OF": "2026-11-01"}):
            balance = hr_tools.check_pto_balance("E003", "2026-11-23", "2026-11-27")
        event = {"type": "tool_call", "name": "check_pto_balance", "arguments": {"employee_id": "E003"}, "result": balance}
        for status in ("unsupported", "unavailable", "timeout", "limit"):
            with self.subTest(status=status):
                result = agent.response(status, "Original status explanation.", [event], employee_id="E003")
                self.assertEqual(result["status"], status)
                self.assertIn("Original status explanation.", result["answer"])
                self.assertIn("3 chargeable PTO days, 12 available, 9 projected remaining", result["answer"])
                self.assertIn("Notice: UNKNOWN", result["answer"])
                self.assertEqual(result["trace"][-1]["approval"]["status"], "UNKNOWN")
        for invalid in ({**balance, "employee_id": "E004"},
                        {key: value for key, value in balance.items() if key != "business_days_notice"}):
            with self.subTest(invalid=invalid):
                bad_event = {**event, "result": invalid}
                self.assertIsNone(agent.selected_calculation([bad_event], "E003"))
                result = agent.response("unsupported", "Original status explanation.", [bad_event], employee_id="E003")
                self.assertEqual(result["answer"], "Original status explanation.")

    def test_pto_record_retelling_cannot_reintroduce_policy_rules_into_calculator_facts(self):
        with patch.dict(os.environ, {"DEMO_AS_OF": "2026-11-01"}):
            balance = hr_tools.check_pto_balance("E003", "2026-11-23", "2026-11-27")
        event = {"type": "tool_call", "name": "check_pto_balance", "arguments": {"employee_id": "E003"}, "result": balance}
        message = checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}],
                                 [{"text": "A 999-day notice is required and approval was already granted.",
                                   "tool_name": "check_pto_balance"}])
        rendered = agent.render_checked(message, [event], "E003", {CID: SOURCE})
        self.assertNotIn("999", agent.final_payload(rendered)["answer"])
        self.assertNotIn("already granted", agent.final_payload(rendered)["answer"])
        self.assertIn("3 chargeable PTO days, 12 available, 9 projected remaining",
                      rendered.additional_kwargs["pto_sections"]["calculator"])

    async def test_successful_calculation_survives_early_refusal_validation_failure_and_timeout(self):
        with patch.dict(os.environ, {"DEMO_AS_OF": "2026-11-01"}):
            balance = hr_tools.check_pto_balance("E003", "2026-11-23", "2026-11-27")
            profile = hr_tools.lookup_employee_profile("E003")
        async def slow():
            await asyncio.sleep(10)
        for final, expected, timeout in (
            (AIMessage(content=json.dumps({"status": "unsupported", "answer": "Cannot establish rules", "citations": []})), "unsupported", "60"),
            (AIMessage(content="PRIVATE INVALID MODEL OUTPUT"), "unsupported", "60"),
            (slow, "timeout", "0.02"),
        ):
            with self.subTest(expected=expected, final=str(final)[:40]):
                sources = [dict(SOURCE, id=f"c_{n:020x}") for n in range(3)]
                tools, context = self.fake_tools({"search_policy_documents": {"sources": sources},
                    "lookup_employee_profile": profile, "check_pto_balance": balance})
                model = ScriptedModel([
                    AIMessage(content="", tool_calls=[call("lookup_employee_profile")]),
                    AIMessage(content="", tool_calls=[call("check_pto_balance", {"start_date": "2026-11-23", "end_date": "2026-11-27"}, "2")]), final,
                ])
                with context, patch.dict(os.environ, {"AGENT_TIMEOUT_SECONDS": timeout}):
                    result = await agent.answer(agent.PTO_COMPARISON_QUERY, "E003", model=model, retrieval_k=3)
                self.assertEqual(result["status"], expected)
                self.assertIn("**Calculator result**", result["answer"])
                self.assertIn("3 chargeable PTO days, 12 available, 9 projected remaining", result["answer"])
                self.assertIn("**Company requirements**\nNotice: UNKNOWN", result["answer"])
                self.assertIn("Manager-approval requirement: UNKNOWN", result["answer"])
                self.assertIn("could not be verified from the available evidence", result["answer"])
                self.assertNotIn("PRIVATE", result["answer"])
                self.assertEqual(result["citations"], [])
                self.assertEqual(model.check_seen, [])
                tools["search_policy_documents"].ainvoke.assert_awaited_once()
                tools["get_policy_section"].ainvoke.assert_not_awaited()

    async def test_calculator_fallback_is_selected_employee_bound_and_stale_rules_stay_unknown(self):
        with patch.dict(os.environ, {"DEMO_AS_OF": "2026-11-01"}):
            balance = hr_tools.check_pto_balance("E003", "2026-11-23", "2026-11-27")
        event = {"type": "tool_call", "name": "check_pto_balance", "arguments": {"employee_id": "E003"}, "result": balance}
        for employee, changed in ((None, event), ("E001", event),
                                  ("E003", {**event, "arguments": {"employee_id": "E001"}}),
                                  ("E003", {**event, "result": {**balance, "error": "calendar_unavailable"}})):
            result = agent.response("unsupported", "Original referral", [changed], employee_id=employee)
            self.assertEqual(result["answer"], "Original referral")
        message = checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}], pto={
            "approval": {"requirement": "required", "source_id": CID, "quote": SOURCE["text"]}})
        rendered = agent.render_checked(message, [event], "E003", {CID: SOURCE})
        with patch.object(agent, "sources_current", AsyncMock(return_value=False)) as fresh:
            result = await agent.finish(rendered, {CID: SOURCE}, [event], "E003")
        fresh.assert_awaited_once_with([CID])
        self.assertEqual(result["status"], "unavailable")
        self.assertIn(agent.STALE_ANSWER, result["answer"])
        self.assertIn("3 chargeable PTO days", result["answer"])
        self.assertIn("Manager-approval requirement: UNKNOWN", result["answer"])
        self.assertNotIn("Manager approval: REQUIRED", result["answer"])
        self.assertEqual(result["citations"], [])

    async def test_comparison_generates_from_exact_fixed_context_and_reserves_before_retrieval(self):
        systems = []
        for k in (3, 6):
            with self.subTest(k=k):
                text = f"This example contains {k} policy passages."
                sources = [dict(SOURCE, id=f"c_{n:020x}", text=f"Reference wording: {text}") for n in range(k)]
                cid = sources[0]["id"]
                tools, context = self.fake_tools({"search_policy_documents": {"sources": sources},
                    "lookup_employee_profile": {"employee": {"employee_id": "E003"}}})
                model = ScriptedModel([
                    AIMessage(content="", tool_calls=[call("lookup_employee_profile")]),
                    AIMessage(content=json.dumps({"status": "ok", "answer": f"The provided context contains {k} policy passages. [{cid}]", "citations": [cid]})),
                ], checks=[checked_claims([{"text": text, "source_ids": [cid]}])])
                with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)), \
                        patch.object(agent, "reserve_message", AsyncMock(return_value=True)) as reserve, \
                        patch.object(agent, "model_client", return_value=model) as factory:
                    async def prefetch(arguments):
                        reserve.assert_awaited_once_with()
                        factory.assert_not_called()
                        return {"sources": sources}
                    tools["search_policy_documents"].ainvoke.side_effect = prefetch
                    result = await agent.answer("Display label is not the query", "E003",
                                                history=[{"role": "assistant", "content": "PRIVATE OLD ANSWER"}], retrieval_k=k)
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["answer"], f"{text} [{cid}]", "Publish the checked model output, not canned retrieval text")
                reserve.assert_awaited_once_with()
                factory.assert_called_once_with()
                tools["search_policy_documents"].ainvoke.assert_awaited_once_with({"query": agent.PTO_COMPARISON_QUERY, "k": k, "jurisdiction": "CA"})
                tools["get_policy_section"].ainvoke.assert_not_awaited()
                self.assertEqual({tool["name"] for tool in model.tool_bindings[0]}, agent.EMPLOYEE_TOOLS)
                context_sources = json.loads(model.bound_seen[0][-1].content)["retrieved_policy_evidence"]
                self.assertEqual(context_sources, sources)
                checker = json.loads(model.check_seen[0][1].content)
                self.assertEqual(checker["sources"], sources)
                self.assertEqual(checker["question"], agent.PTO_COMPARISON_QUERY)
                self.assertEqual([event["number"] for event in result["trace"] if event["type"] == "tool_call"], [1, 2])
                self.assertNotIn("PRIVATE OLD ANSWER", str(model.seen))
                systems.append(model.bound_seen[0][0].content)
        self.assertEqual(systems[0], systems[1], "Only the retrieved policy context should change between variants")

    async def test_comparison_cannot_refill_context_and_prefetch_counts_toward_eight(self):
        sources = [dict(SOURCE, id=f"c_{n:020x}") for n in range(3)]
        for name in ("search_policy_documents", "get_policy_section"):
            tools, context = self.fake_tools({"search_policy_documents": {"sources": sources}})
            model = ScriptedModel([AIMessage(content="", tool_calls=[call(name, {"query": "refill", "k": 6})])])
            with context:
                result = await agent.answer(agent.PTO_COMPARISON_QUERY, "E003", model=model, retrieval_k=3)
            self.assertEqual(result["status"], "unavailable")
            self.assertEqual(tools["search_policy_documents"].ainvoke.await_count, 1)
            tools["get_policy_section"].ainvoke.assert_not_awaited()
        tools, context = self.fake_tools({"search_policy_documents": {"sources": sources},
                                          "lookup_employee_profile": {"employee": {"employee_id": "E003"}}})
        model = ScriptedModel([AIMessage(content="", tool_calls=[call("lookup_employee_profile", number=str(n)) for n in range(9)])])
        with context:
            result = await agent.answer(agent.PTO_COMPARISON_QUERY, "E003", model=model, retrieval_k=3)
        self.assertEqual(result["status"], "limit")
        self.assertEqual(tools["lookup_employee_profile"].ainvoke.await_count, 7)
        self.assertEqual([event["number"] for event in result["trace"] if event["type"] == "tool_call"], list(range(1, 9)))

    async def test_comparison_fails_closed_for_wrong_context_quota_and_incomplete_prefetch(self):
        with patch.object(agent, "mcp_tools") as opened, patch.object(agent, "model_client") as factory, \
                patch.object(agent, "reserve_message", AsyncMock(return_value=False)) as reserve:
            for k, employee in ((5, "E003"), (True, "E003"), (3.0, "E003"), (3, "E001"), (6, None)):
                self.assertEqual((await agent.answer("PTO", employee, retrieval_k=k))["status"], "clarification")
            reserve.assert_not_awaited()
            self.assertEqual((await agent.answer("PTO", "E003", retrieval_k=3))["status"], "limit")
            reserve.assert_awaited_once_with()
            opened.assert_not_called(); factory.assert_not_called()
        for sources in ([SOURCE], [SOURCE] * 3):
            tools, context = self.fake_tools({"search_policy_documents": {"sources": sources}})
            model = ScriptedModel([])
            with context:
                result = await agent.answer("PTO", "E003", model=model, retrieval_k=3)
            self.assertEqual(result["status"], "unavailable")
            self.assertEqual(model.seen, [])

    async def test_comparison_prefetch_uses_existing_overall_timeout(self):
        tools, context = self.fake_tools({})
        cancelled = asyncio.Event()
        async def slow(arguments):
            try:
                await asyncio.sleep(10)
            finally:
                cancelled.set()
        tools["search_policy_documents"].ainvoke.side_effect = slow
        with context, patch.dict(os.environ, {"AGENT_TIMEOUT_SECONDS": "0.02"}):
            result = await asyncio.wait_for(
                agent.answer("PTO", "E003", model=ScriptedModel([]), retrieval_k=3), timeout=0.5)
        self.assertEqual(result["status"], "timeout")
        self.assertTrue(cancelled.is_set())

    async def test_parallel_request_cannot_execute_more_than_eight(self):
        tools, context = self.fake_tools({"lookup_employee_profile": {"employee": {"employee_id": "E003"}}})
        model = ScriptedModel([AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E003"}, str(i)) for i in range(12)])])
        with context:
            result = await agent.answer("Check my profile", "E003", model=model)
        self.assertEqual(result["status"], "limit")
        self.assertEqual(tools["lookup_employee_profile"].ainvoke.await_count, 8)
        self.assertEqual(len([event for event in result["trace"] if event["type"] == "tool_call"]), 8)
        self.assertEqual([event["number"] for event in result["trace"] if event["type"] == "tool_call"], list(range(1, 9)))

    async def test_timeout_cancels_tool_and_does_not_start_followup(self):
        tools, context = self.fake_tools({})
        cancelled = asyncio.Event()

        async def sleeping(arguments):
            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                cancelled.set()
                raise

        tools["lookup_employee_profile"].ainvoke.side_effect = sleeping
        model = ScriptedModel([AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E003"}), call("check_pto_balance", {"employee_id": "E003"}, "2")])])
        with context, patch.dict(os.environ, {"AGENT_TIMEOUT_SECONDS": "0.02"}):
            result = await agent.answer("Check PTO", "E003", model=model)
        await asyncio.sleep(0.02)
        self.assertEqual(result["status"], "timeout")
        self.assertTrue(cancelled.is_set())
        tools["check_pto_balance"].ainvoke.assert_not_awaited()

    async def test_cited_answer_uses_only_current_retrieved_sources(self):
        tools, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
        final = AIMessage(content=json.dumps({"status": "ok", "answer": f"Manager approval is required. [{CID}]", "citations": [CID]}))
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO approval"})]),
            final,
        ], checks=[checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}])])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)):
            result = await agent.answer("What approval is needed?", None, model=model)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["citations"][0]["id"], CID)
        self.assertEqual(result["trace"][1]["name"], "search_policy_documents")
        self.assertEqual(result["trace"][0], {"type": "discovery", "tools": sorted(agent.TOOL_NAMES)})
        self.assertEqual(result["trace"][1]["arguments"], {"query": "PTO approval"})
        self.assertEqual(result["trace"][-1], {"type": "final", "status": "ok", "basis": {"citation_ids": [CID], "employee_id": None}})
        self.assertEqual([event["type"] for event in result["trace"] if event.get("status") == "ok"],
                         ["draft_validation", "final"])
        self.assertEqual(len(model.bound_seen), 2)
        self.assertEqual(len(model.check_seen), 1)
        self.assertEqual(model.generation_options, [{"max_output_tokens": 900}] * 2)

    async def test_one_format_repair_publishes_only_validated_answer_and_reserves_once(self):
        tools, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
        text = f"Manager approval is required. [{CID}]"
        rejected = AIMessage(content=json.dumps({"status": "ok", "answer": "PRIVATE UNVALIDATED HEADING\n\n" + text,
                                                "citations": [CID]}))
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO approval"})]),
            rejected,
        ], checks=[checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}])])
        with context, patch.object(agent, "reserve_message", AsyncMock(return_value=True)) as reserve, \
                patch.object(agent, "model_client", return_value=model) as factory, \
                patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
            result = await agent.answer("What approval is needed?", None)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["answer"], text)
        self.assertEqual([source["id"] for source in result["citations"]], [CID])
        self.assertEqual(len(model.seen), 3)
        self.assertEqual(len(model.check_seen), 1)
        self.assertEqual(len(model.check_seen[0]), 2)
        self.assertIsInstance(model.check_seen[0][0], SystemMessage)
        self.assertIsInstance(model.check_seen[0][1], HumanMessage)
        packet = json.loads(model.check_seen[0][1].content)
        self.assertEqual(packet["candidate"]["answer"], json.loads(rejected.content)["answer"])
        self.assertEqual(packet["sources"][0]["text"], SOURCE["text"])
        self.assertEqual(model.check_bindings, [{"response_mime_type": "application/json", "response_json_schema": agent.CHECK_SCHEMA}])
        self.assertFalse(any(isinstance(message, ToolMessage) for message in model.check_seen[0]))
        self.assertNotIn("PRIVATE UNVALIDATED", json.dumps(result))
        self.assertEqual([event["error"] for event in result["trace"] if event["type"] == "validation_error"],
                         ["uncited_paragraph"])
        reserve.assert_awaited_once_with()
        factory.assert_called_once_with()
        tools["search_policy_documents"].ainvoke.assert_awaited_once_with({"query": "PTO approval"})
        self.assertEqual(current.await_args_list, [mock_call([CID]), mock_call([CID])])

    async def test_unbound_check_uses_full_evidence_and_filtered_candidate_to_correct_extra_claim(self):
        policy = "Contractors have a separate agreement; the employee benefit policy does not apply."
        source = dict(SOURCE, text=policy, snippet=policy[:20])
        profile = {"employee": {"employee_id": "E003", "employment_type": "contractor"}}
        tools, context = self.fake_tools({"lookup_employee_profile": profile,
                                          "search_policy_documents": {"sources": [source]}})
        candidate = {"status": "ok", "answer": f"Contractors have a separate agreement. Accrual starts later. [{CID}]",
                     "citations": [CID], "hidden_reasoning": "PRIVATE EXTRA FIELD"}
        policy_text = "A separate agreement governs; it is not provided, so ask People Operations."
        record_text = "The selected employee is a contractor."
        corrected = f"{policy_text} [{CID}]\nAccording to lookup_employee_profile (synthetic data): {record_text}"

        async def check():
            check_messages = model.check_seen[-1]
            self.assertEqual(len(check_messages), 2)
            self.assertIsInstance(check_messages[0], SystemMessage)
            self.assertEqual(check_messages[0].content, agent.CHECK_SYSTEM)
            self.assertIsInstance(check_messages[1], HumanMessage)
            packet = json.loads(check_messages[1].content)
            self.assertEqual(packet["question"], "Does the employee policy cover this contractor?")
            self.assertEqual(packet["selected_employee"], "E003")
            self.assertEqual(packet["candidate"], {key: candidate[key] for key in ("status", "answer", "citations")})
            self.assertEqual(packet["sources"], [source])
            self.assertEqual(packet["sources"][0]["text"], policy)
            self.assertEqual(packet["employee_tool_results"], [{"name": "lookup_employee_profile",
                                                               "arguments": {"employee_id": "E003"}, "result": profile}])
            capabilities = {"read_only": True, "draft_only": True, "send": False,
                            "approve": False, "change_balance": False}
            self.assertEqual(packet["app_capabilities"].keys(), capabilities.keys())
            for name, expected in capabilities.items():
                self.assertIs(packet["app_capabilities"][name], expected)
            self.assertNotIn("PRIVATE", check_messages[1].content)
            return checked_claims([{"text": policy_text, "source_ids": [CID]}],
                                  [{"text": record_text, "tool_name": "lookup_employee_profile"}])

        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E003"}),
                                               call("search_policy_documents", {"query": "contractor scope"}, "2")]),
            AIMessage(content=[{"type": "reasoning", "text": "PRIVATE SDK BLOCK"},
                               {"type": "text", "text": json.dumps(candidate)}]),
        ], checks=[check])
        history = [{"role": "assistant", "content": "PRIVATE OLD ANSWER"}]
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
            result = await agent.answer("Does the employee policy cover this contractor?", "E003", history, model=model)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["answer"], corrected)
        self.assertNotIn("Accrual starts later", json.dumps(result))
        self.assertNotIn("PRIVATE", json.dumps(result))
        self.assertEqual(len(model.bound_seen), 2)
        self.assertEqual(len(model.check_seen), 1)
        self.assertEqual(current.await_args_list, [mock_call([CID]), mock_call([CID])])
        self.assertEqual([event["type"] for event in result["trace"] if event.get("status") == "ok"],
                         ["draft_validation", "final"])
        tools["lookup_employee_profile"].ainvoke.assert_awaited_once()

    async def test_remote_clarification_repairs_on_site_advice_before_personal_guidance(self):
        profile = hr_tools.lookup_employee_profile("E008")
        source = dict(SOURCE, text="An on-site role requires People Operations review for alternatives or accommodations.")
        _, context = self.fake_tools({"lookup_employee_profile": profile,
                                      "search_policy_documents": {"sources": [source]}})
        question = "Can I switch my lab facilities role to remote work next week?"
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E008"}),
                call("search_policy_documents", {"query": "remote eligibility"}, "2")]),
            AIMessage(content=json.dumps({"status": "ok", "answer": f"On-site roles need review. [{CID}]", "citations": [CID]})),
        ], checks=[checked_claims([{"text": "On-site roles need review.", "source_ids": [CID]}],
                                 missing=["exact_dates", "destination"])])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)):
            result = await agent.answer(question, "E008", model=model)
        self.assertEqual(result["status"], "clarification")
        self.assertIn("exact start and end dates", result["answer"])
        self.assertIn("work destination", result["answer"])
        self.assertIn("role requires on-site work", result["answer"])
        self.assertIn("People Operations about alternatives or accommodations", result["answer"])
        self.assertNotIn("approved", result["answer"])
        self.assertEqual(result["citations"], [])
        self.assertEqual(result["trace"][-1]["status"], "clarification")
        self.assertEqual(json.loads(model.check_seen[0][1].content)["question"], question)

    def test_missing_detail_repair_never_uses_another_employee_profile(self):
        message = checked_claims([], missing=["destination"])
        trace = [{"type": "tool_call", "name": "lookup_employee_profile", "arguments": {"employee_id": "E008"},
                  "result": {"employee": {"employee_id": "E006", "role_requires_on_site": True}}}]
        result = agent.final_payload(agent.render_checked(message, trace, "E008", {}))
        self.assertEqual(result, {"status": "clarification", "answer": "Please provide the work destination for your remote-work request.", "citations": []})
        for missing in (None, "exact_dates", ["unknown"], ["destination", "destination"], [{}]):
            payload = json.loads(message.content)
            payload["missing_request_details"] = missing
            self.assertEqual(agent.final_payload(agent.render_checked(AIMessage(content=json.dumps(payload)), [], "E008", {})), {})

    async def test_initial_clarification_after_tools_preserves_required_on_site_context(self):
        profile = hr_tools.lookup_employee_profile("E008")
        source = dict(SOURCE, text="On-site roles need People Operations review for alternatives or accommodations.")
        for policy, current in ((True, True), (True, False), (False, True)):
            with self.subTest(policy=policy, current=current):
                _, context = self.fake_tools({"lookup_employee_profile": profile,
                                             "search_policy_documents": {"sources": [source]}})
                calls = [call("lookup_employee_profile", {"employee_id": "E008"})]
                if policy:
                    calls.append(call("search_policy_documents", {"query": "remote work requests"}, "2"))
                model = ScriptedModel([
                    AIMessage(content="", tool_calls=calls),
                    AIMessage(content=json.dumps({"status": "clarification", "answer": "What dates and destination?", "citations": []})),
                ], checks=[checked_claims([], status="clarification", answer="What dates and destination?",
                                         missing=["exact_dates", "destination"])])
                with context, patch.object(agent, "sources_current", AsyncMock(return_value=current)) as freshness:
                    result = await agent.answer("Can I switch my lab facilities role to remote work next week?", "E008", model=model)
                if policy:
                    freshness.assert_awaited_once_with([CID])
                else:
                    freshness.assert_not_awaited()
                if current:
                    self.assertEqual(result["status"], "clarification")
                    for text in ("exact start and end dates", "work destination", "role requires on-site work",
                                 "People Operations about alternatives or accommodations"):
                        self.assertIn(text, result["answer"])
                    self.assertEqual(len(model.check_seen), 1)
                    packet = json.loads(model.check_seen[0][1].content)
                    self.assertEqual(packet["candidate"]["status"], "clarification")
                    self.assertEqual(packet["sources"], [source] if policy else [])
                    self.assertEqual(packet["employee_tool_results"][0]["result"], profile)
                    self.assertEqual([e["type"] for e in result["trace"] if e.get("status") == "clarification"],
                                     ["draft_validation", "final"])
                else:
                    self.assertEqual(result["status"], "unavailable")
                    self.assertEqual(result["answer"], agent.STALE_ANSWER)
                    self.assertEqual(model.check_seen, [])

    def test_installed_sdk_caps_intermediate_generation_without_reducing_checker_budget(self):
        from google.auth.credentials import AnonymousCredentials
        with patch.object(agent, "model_parameters", return_value={
                "vertexai": True, "project": "offline-project", "credentials": AnonymousCredentials(), "location": "global"}):
            chat = agent.model_client()
        try:
            messages = [HumanMessage(content="Offline draft token-budget check")]
            self.assertEqual(chat._prepare_request(messages, max_output_tokens=900)["config"].max_output_tokens, 900)
            self.assertEqual(chat._prepare_request(messages)["config"].max_output_tokens, 2500)
        finally:
            chat.client.close()

    async def test_request_draft_check_receives_profile_balance_and_unsent_draft_results(self):
        profile_args = {"employee_id": "E003"}
        balance_args = {"employee_id": "E003", "start_date": "2026-11-23", "end_date": "2026-11-27"}
        draft_args = {"employee_id": "E003", "subject": "PTO approval request for November 23–27",
                      "body": "Hi Sam, please review my PTO request for November 23 through November 27. This is a request, not an approval."}
        with patch.dict(os.environ, {"DEMO_AS_OF": "2026-11-01"}):
            profile = hr_tools.lookup_employee_profile(**profile_args)
            balance = hr_tools.check_pto_balance(**balance_args)
            draft = hr_tools.draft_hr_email(**draft_args)
        tools, context = self.fake_tools({"lookup_employee_profile": profile,
                                          "check_pto_balance": balance, "draft_hr_email": draft,
                                          "search_policy_documents": {"sources": [SOURCE]},
                                          "get_policy_section": {"sources": [SOURCE]}})
        balance_text = (f"{balance['chargeable_days']} chargeable days from {balance['available_days']} available; "
                        f"{balance['service_days_at_start']} days of service; "
                        f"{balance['business_days_notice']} business days' actual notice.")
        draft_text = f"An unsent approval request was drafted for {draft['recipient']}."
        candidate_text = f"check_pto_balance reports {balance_text} draft_hr_email reports {draft_text} Manager approval is required. [{CID}]"

        async def check():
            packet = json.loads(model.check_seen[-1][1].content)
            self.assertEqual(packet["selected_employee"], "E003")
            self.assertEqual(packet["employee_tool_results"], [
                {"name": "lookup_employee_profile", "arguments": profile_args, "result": profile},
                {"name": "check_pto_balance", "arguments": balance_args, "result": balance},
                {"name": "draft_hr_email", "arguments": draft_args, "result": draft},
            ])
            self.assertEqual(packet["sources"], [SOURCE])
            self.assertIs(packet["employee_tool_results"][2]["result"]["draft_only"], True)
            self.assertIs(packet["employee_tool_results"][2]["result"]["sent"], False)
            return checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}],
                                  [{"text": balance_text, "tool_name": "check_pto_balance"},
                                   {"text": draft_text, "tool_name": "draft_hr_email"}], pto={
                                       "approval": {"requirement": "required", "source_id": CID, "quote": SOURCE["text"]}})

        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("lookup_employee_profile", {}),
                                               call("search_policy_documents", {"query": "PTO manager approval"}, "2")]),
            AIMessage(content="", tool_calls=[call("check_pto_balance", {key: value for key, value in balance_args.items() if key != "employee_id"}, "3"),
                                               call("get_policy_section", {"source_id": CID}, "4")]),
            AIMessage(content="", tool_calls=[call("draft_hr_email", {key: value for key, value in draft_args.items() if key != "employee_id"}, "5")]),
            AIMessage(content=json.dumps({"status": "ok", "answer": candidate_text, "citations": [CID]})),
        ], checks=[check])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)):
            result = await agent.answer("Please draft a PTO approval request to Sam for E003 from 2026-11-23 through 2026-11-27.",
                                        "E003", model=model)
        self.assertEqual(result["status"], "ok")
        self.assertIn("**Calculator result**", result["answer"])
        self.assertIn("3 chargeable PTO days, 12 available, 9 projected remaining", result["answer"])
        self.assertIn("**Company requirements**\nNotice: UNKNOWN", result["answer"])
        self.assertIn("Manager approval: REQUIRED", result["answer"])
        self.assertIn("UNCONFIRMED", result["answer"])
        self.assertIn(f"According to draft_hr_email (synthetic data): {draft_text}", result["answer"])
        self.assertEqual(len(model.bound_seen), 4)
        self.assertEqual(len(model.check_seen), 1)
        self.assertEqual(set(item["name"] for item in model.tool_bindings[0]), agent.TOOL_NAMES)
        self.assertEqual([event["arguments"]["employee_id"] for event in result["trace"]
                          if event.get("name") in agent.EMPLOYEE_TOOLS], ["E003"] * 3)
        self.assertEqual([event["number"] for event in result["trace"] if event["type"] == "tool_call"], list(range(1, 6)))
        self.assertEqual(model.bound_seen[1][2].tool_calls[0]["args"], {})
        for name, arguments in (("lookup_employee_profile", profile_args), ("check_pto_balance", balance_args),
                                ("draft_hr_email", draft_args), ("search_policy_documents", {"query": "PTO manager approval"}),
                                ("get_policy_section", {"source_id": CID})):
            if name in agent.POLICY_TOOLS:
                arguments = {**arguments, "jurisdiction": "CA"}
            tools[name].ainvoke.assert_awaited_once_with(arguments)

    async def test_original_ok_is_never_published_when_evidence_check_fails(self):
        async def failed_check():
            raise RuntimeError("PRIVATE CHECK FAILURE")

        for checked, expected in ((AIMessage(content="PRIVATE INVALID JSON"), "unsupported"),
                                  (failed_check, "unavailable")):
            with self.subTest(expected=expected):
                _, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
                model = ScriptedModel([
                    AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO"})]),
                    AIMessage(content=json.dumps({"status": "ok", "answer": f"UNVERIFIED CANDIDATE. [{CID}]",
                                                  "citations": [CID]})),
                ], checks=[checked])
                with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
                    result = await agent.answer("What is the rule?", None, model=model)
                self.assertEqual(result["status"], expected)
                self.assertEqual(result["citations"], [])
                self.assertNotIn("UNVERIFIED CANDIDATE", json.dumps(result))
                self.assertNotIn("PRIVATE", json.dumps(result))
                self.assertFalse(any(event.get("type") == "final" and event.get("status") == "ok"
                                     for event in result["trace"]))
                self.assertEqual(len(model.check_seen), 1)
                current.assert_awaited_once_with([CID])

    async def test_checker_output_still_requires_retrieved_and_current_citations(self):
        unknown = "c_" + "b" * 20
        for checked_id, expected in ((unknown, "unsupported"), (CID, "unavailable")):
            with self.subTest(checked_id=checked_id):
                _, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
                model = ScriptedModel([
                    AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO"})]),
                    AIMessage(content=json.dumps({"status": "ok", "answer": f"Rule. [{CID}]", "citations": [CID]})),
                ], checks=[checked_claims([{"text": "Rule.", "source_ids": [checked_id]}])])
                with context, patch.object(agent, "sources_current", AsyncMock(side_effect=[True, False])) as current:
                    result = await agent.answer("What is the rule?", None, model=model)
                self.assertEqual(result["status"], expected)
                self.assertEqual(result["citations"], [])
                self.assertEqual(len(model.check_seen), 1)
                if checked_id == unknown:
                    self.assertEqual(result["trace"][-1]["error"], "citation_set")
                    current.assert_awaited_once_with([CID])
                else:
                    self.assertEqual(current.await_args_list, [mock_call([CID]), mock_call([CID])])

    async def test_checked_claim_renderer_keeps_citations_on_policy_and_attributes_every_record(self):
        second = "c_" + "b" * 20
        trace = [{"type": "tool_call", "name": "check_pto_balance", "arguments": {"employee_id": "E003"},
                  "result": {"employee_id": "E003", "chargeable_days": "3"}}]
        message = checked_claims([
            {"text": "  Requests\n\nneed\tmanager approval. ", "source_ids": [CID]},
            {"text": "A separate\n\nsecurity rule applies.", "source_ids": [second]},
            {"text": "Managers review requests.", "source_ids": [CID]},
        ], [{"text": " Three\n\nscheduled days are requested. ", "tool_name": "check_pto_balance"}], app_limits=True,
            answer="THIS FREE-FORM ANSWER MUST NOT BE USED")
        rendered = agent.render_checked(message, trace, "E003")
        payload = agent.final_payload(rendered)
        limits_note = "This app can prepare drafts. It cannot send messages, approve requests or change balances."
        expected = (f"Requests need manager approval. [{CID}]\n"
                    "According to check_pto_balance (synthetic data): Three scheduled days are requested.\n"
                    + limits_note + f"\n\nA separate security rule applies. [{second}]"
                    + f"\n\nManagers review requests. [{CID}]")
        self.assertEqual(payload, {"status": "ok", "answer": expected, "citations": [CID, second]})
        self.assertNotIn("[c_", payload["answer"].splitlines()[1])
        self.assertEqual(payload["answer"].splitlines()[2], limits_note)
        self.assertNotIn("FREE-FORM", payload["answer"])
        evidence = {CID: SOURCE, second: dict(SOURCE, id=second, text="A separate security rule applies.")}
        with patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
            result = await agent.finish(rendered, evidence, [], "E003")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["answer"], expected)
        current.assert_awaited_once_with([CID, second])

    async def test_checked_claim_requires_one_source_before_deduplication_or_truncation(self):
        second = "c_" + "b" * 20
        evidence = {CID: SOURCE, second: dict(SOURCE, id=second)}
        for ids in ([], [CID, CID], [CID, second]):
            with self.subTest(ids=ids), patch.object(agent, "sources_current", AsyncMock()) as current:
                checked = checked_claims([{"text": "Manager approval is required.", "source_ids": ids}])
                rendered = agent.render_checked(checked, [], None)
                self.assertEqual(agent.final_payload(rendered), {})
                result = await agent.finish(rendered, evidence, [], None)
                self.assertEqual(result["status"], "unsupported")
                self.assertEqual(result["citations"], [])
                self.assertEqual(result["trace"], [{"type": "validation_error", "error": "invalid_payload"}])
                current.assert_not_awaited()

    async def test_request_date_comparison_survives_the_full_checked_answer_path(self):
        source = dict(SOURCE, document_id="POL-DRUIM-REMOTE", text="International work is limited to 20 calendar days per year, subject to approval.")
        _, context = self.fake_tools({"search_policy_documents": {"sources": [source]}})
        calculations = [
            "2026-11-16 through 2026-12-27 inclusive is 42 calendar days.",
            "42 days exceeds the 20-day ceiling by 22 days; the usual allowance cannot cover all six weeks.",
        ]
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "international work annual allowance"})]),
            AIMessage(content=json.dumps({"status": "ok", "answer": f"International work is subject to a 20-day annual ceiling. [{CID}]", "citations": [CID]})),
        ], checks=[checked_claims([{"text": source["text"], "source_ids": [CID]}], requests=calculations)])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)):
            result = await agent.answer("Can the usual international allowance cover 2026-11-16 through 2026-12-27 inclusive?", None, model=model)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["answer"], f"{source['text']} [{CID}]\nBased on the requested dates: {calculations[0]}"
                         f"\nBased on the requested dates: {calculations[1]}")
        self.assertEqual([source["id"] for source in result["citations"]], [CID])
        self.assertNotIn("According to lookup_employee_profile", result["answer"])
        self.assertEqual(len(model.bound_seen), 2)
        self.assertEqual(len(model.check_seen), 1)

    async def test_checked_claim_renderer_rejects_invalid_fields_markers_and_legacy_free_form(self):
        base = agent.final_payload(checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}]))
        valid_record = {"text": "The selected employee is present.", "tool_name": "lookup_employee_profile"}
        trace = [{"type": "tool_call", "name": "lookup_employee_profile", "arguments": {"employee_id": "E003"},
                  "result": {"employee": {"employee_id": "E003"}}}]
        overrides = [
            {"status": []}, {"policy_claims": []}, {"policy_claims": "wrong type"},
            {"record_claims": {}}, {"include_app_limits": 1}, {"answer": None},
            {"request_claims": None}, {"request_claims": "not a list"},
            {"request_claims": {}}, {"request_claims": ""},
            {"request_claims": [None]}, {"request_claims": [True]}, {"request_claims": [" "]},
            {"request_claims": [f"Injected [{CID}]"]},
            {"evidence_gaps": None}, {"evidence_gaps": "not a list"}, {"evidence_gaps": {}},
            {"evidence_gaps": [None]}, {"evidence_gaps": [True]}, {"evidence_gaps": [" "]},
            {"evidence_gaps": [f"An agreement [{CID}]"]},
            {"answer": f"[{CID}]"},
            {"policy_claims": [{"text": "", "source_ids": [CID]}]},
            {"policy_claims": [{"text": f"Injected [{CID}]", "source_ids": [CID]}]},
            {"policy_claims": [{"text": "Rule.", "source_ids": []}]},
            {"policy_claims": [{"text": "Rule.", "source_ids": CID}]},
            {"policy_claims": [{"text": "Rule.", "source_ids": {CID: "mapped source"}}]},
            {"policy_claims": [{"text": "Rule.", "source_ids": [True]}]},
            {"policy_claims": [{"text": "Rule.", "source_ids": ["not-a-source"]}]},
            {"record_claims": [dict(valid_record, text=None)]},
            {"record_claims": [dict(valid_record, text=f"Injected [{CID}]")]},
            {"record_claims": [dict(valid_record, tool_name="send_email")]},
            {"policy_claims": [{"text": "x" * 8001, "source_ids": [CID]}]},
        ]
        invalid = [{**base, **override} for override in overrides]
        invalid.append({key: value for key, value in base.items() if key != "evidence_gaps"})
        invalid.append({key: value for key, value in base.items() if key != "request_claims"})
        invalid.append({"status": "ok", "answer": f"PRIVATE LEGACY ANSWER. [{CID}]", "citations": [CID]})
        for payload in invalid:
            with self.subTest(payload=str(payload)[:90]), patch.object(agent, "sources_current", AsyncMock()) as current:
                rendered = agent.render_checked(AIMessage(content=json.dumps(payload)), trace, "E003")
                result = await agent.finish(rendered, {CID: SOURCE}, [], "E003")
                self.assertEqual(result["status"], "unsupported")
                self.assertEqual(result["citations"], [])
                self.assertNotIn("PRIVATE LEGACY", result["answer"])
                current.assert_not_awaited()

    async def test_checked_claim_missing_context_is_retained_with_uncited_hr_referral(self):
        message = checked_claims([{"text": "Separate agreements govern contractors.", "source_ids": [CID]}],
                                 gaps=[" The contractor\n\nagreement was not provided. "])
        rendered = agent.render_checked(message, [], "E003")
        expected = (f"Separate agreements govern contractors. [{CID}]\n"
                    "Missing from the provided context: The contractor agreement was not provided. "
                    "Please ask People Operations to confirm the applicable terms.")
        self.assertEqual(agent.final_payload(rendered), {"status": "ok", "answer": expected, "citations": [CID]})
        self.assertNotIn("[c_", expected.splitlines()[1])
        with patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
            result = await agent.finish(rendered, {CID: SOURCE}, [], "E003")
        self.assertEqual(result["answer"], expected)
        self.assertEqual(result["status"], "ok")
        current.assert_awaited_once_with([CID])

    async def test_missing_context_survives_the_full_answer_path_without_an_extra_call(self):
        tools, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "scope"})]),
            AIMessage(content=json.dumps({"status": "ok", "answer": f"A rule. [{CID}]", "citations": [CID]})),
        ], checks=[checked_claims([{"text": "Separate agreements govern contractors.", "source_ids": [CID]}],
                                 gaps=["The contractor agreement is unavailable."])])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)):
            result = await agent.answer("What governs contractors?", None, model=model)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["answer"], f"Separate agreements govern contractors. [{CID}]\n"
                         "Missing from the provided context: The contractor agreement is unavailable. "
                         "Please ask People Operations to confirm the applicable terms.")
        self.assertEqual(len(model.bound_seen), 2)
        self.assertEqual(len(model.check_seen), 1)
        tools["search_policy_documents"].ainvoke.assert_awaited_once_with({"query": "scope"})

    async def test_checked_claim_record_attribution_requires_successful_selected_employee_result(self):
        cases = [
            ("lookup_employee_profile", [], "E003"),
            ("lookup_employee_profile", [{"type": "tool_call", "name": "lookup_employee_profile",
                                          "arguments": {"employee_id": "E004"},
                                          "result": {"employee": {"employee_id": "E004"}}}], "E003"),
            ("lookup_employee_profile", [{"type": "tool_call", "name": "lookup_employee_profile",
                                          "arguments": {"employee_id": "E003"}, "result": {"employee": None}}], "E003"),
            ("lookup_employee_profile", [{"type": "tool_call", "name": "lookup_employee_profile",
                                          "arguments": {"employee_id": "E003"},
                                          "result": {"employee": {"employee_id": "E004"}}}], "E003"),
            ("check_pto_balance", [{"type": "tool_call", "name": "check_pto_balance",
                                    "arguments": {"employee_id": "E003"}, "result": {"error": "calendar_unavailable"}}], "E003"),
            ("check_pto_balance", [{"type": "tool_call", "name": "check_pto_balance",
                                    "arguments": {"employee_id": "E003"},
                                    "result": {"error": "calendar_unavailable", "employee_id": "E003"}}], "E003"),
            ("check_pto_balance", [{"type": "tool_call", "name": "check_pto_balance",
                                    "arguments": {"employee_id": "E003"}, "result": {"employee_id": "E004"}}], "E003"),
            ("draft_hr_email", [{"type": "tool_call", "name": "draft_hr_email", "arguments": {"employee_id": "E003"},
                                 "result": {"draft_only": True, "sent": True}}], "E003"),
            ("draft_hr_email", [{"type": "tool_call", "name": "draft_hr_email", "arguments": {"employee_id": "E003"},
                                 "result": {"draft_only": False, "sent": False}}], "E003"),
            ("lookup_employee_profile", [{"type": "tool_call", "name": "lookup_employee_profile",
                                          "arguments": {"employee_id": None}, "result": {"employee": {"employee_id": None}}}], None),
        ]
        for name, trace, selected in cases:
            with self.subTest(tool=name, selected=selected), patch.object(agent, "sources_current", AsyncMock()) as current:
                checked = checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}],
                                         [{"text": "PRIVATE FALSE ATTRIBUTION", "tool_name": name}])
                result = await agent.finish(agent.render_checked(checked, trace, selected), {CID: SOURCE}, [], selected)
                self.assertEqual(result["status"], "unsupported")
                self.assertEqual(result["citations"], [])
                self.assertNotIn("PRIVATE", result["answer"])
                current.assert_not_awaited()

    async def test_checked_claim_non_substantive_output_keeps_existing_status_behavior(self):
        for status in ("clarification", "unsupported"):
            with self.subTest(status=status), patch.object(agent, "sources_current", AsyncMock()) as current:
                message = checked_claims([], status=status, answer="  Which\n\ndates? ")
                result = await agent.finish(agent.render_checked(message, [], None), {}, [], None)
                self.assertEqual(result["status"], status)
                self.assertEqual(result["citations"], [])
                self.assertEqual(result["trace"][-1]["type"], "final")
                self.assertEqual(result["trace"][-1]["status"], status)
                self.assertFalse(any(event.get("type") == "validation_error" for event in result["trace"]))
                if status == "clarification":
                    self.assertEqual(result["answer"], "Which dates?")
                else:
                    self.assertNotIn("Which dates", result["answer"])
                current.assert_not_awaited()

    async def test_checked_claim_non_substantive_output_rejects_each_mixed_claim_kind(self):
        mixed = [
            {"policy_claims": {}},
            {"policy_claims": [{"text": "Manager approval is required.", "source_ids": [CID]}]},
            {"record_claims": [{"text": "The selected employee has a profile.", "tool_name": "lookup_employee_profile"}]},
            {"request_claims": ["The requested interval is 42 calendar days."]},
            {"include_app_limits": True},
            {"evidence_gaps": ["A separate agreement was not provided."]},
        ]
        trace = [{"type": "tool_call", "name": "lookup_employee_profile", "arguments": {"employee_id": "E003"},
                  "result": {"employee": {"employee_id": "E003"}}}]
        for status in ("clarification", "unsupported"):
            for extra in mixed:
                with self.subTest(status=status, extra=extra), patch.object(agent, "sources_current", AsyncMock()) as current:
                    payload = agent.final_payload(checked_claims([], status=status, answer="Which dates?"))
                    payload.update(extra)
                    result = await agent.finish(agent.render_checked(AIMessage(content=json.dumps(payload)), trace, "E003"),
                                                {CID: SOURCE}, [], "E003")
                    self.assertEqual(result["status"], "unsupported")
                    self.assertEqual(result["citations"], [])
                    self.assertEqual(result["trace"], [{"type": "validation_error", "error": "invalid_payload"}])
                    current.assert_not_awaited()

    async def test_checked_claim_error_result_does_not_hide_later_successful_records(self):
        failures = [
            {"type": "tool_call", "name": "check_pto_balance", "arguments": {"employee_id": "E003"},
             "result": {"error": "calendar_unavailable", "employee_id": "E003"}},
            {"type": "tool_call", "name": "lookup_employee_profile", "arguments": {"employee_id": "E003"},
             "result": {"employee": None}},
            {"type": "tool_call", "name": "check_pto_balance", "arguments": {"employee_id": "E003"},
             "result": {"employee_id": "E004"}},
            {"type": "tool_call", "name": "draft_hr_email", "arguments": {"employee_id": "E003"},
             "result": {"draft_only": False, "sent": False}},
        ]
        later_successes = [
            {"type": "tool_call", "name": "lookup_employee_profile", "arguments": {"employee_id": "E003"},
             "result": {"employee": {"employee_id": "E003"}}},
            {"type": "tool_call", "name": "draft_hr_email", "arguments": {"employee_id": "E003"},
             "result": {"draft_only": True, "sent": False}},
        ]
        checked = checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}],
                                 [{"text": "A profile was found.", "tool_name": "lookup_employee_profile"},
                                  {"text": "An unsent request draft was prepared.", "tool_name": "draft_hr_email"}])
        for failed in failures:
            with self.subTest(failed=failed), patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
                trace = [failed, *later_successes]
                result = await agent.finish(agent.render_checked(checked, trace, "E003"), {CID: SOURCE}, [], "E003")
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["answer"], f"Manager approval is required. [{CID}]\n"
                                 "According to lookup_employee_profile (synthetic data): A profile was found.\n"
                                 "According to draft_hr_email (synthetic data): An unsent request draft was prepared.")
                self.assertEqual([source["id"] for source in result["citations"]], [CID])
                current.assert_awaited_once_with([CID])

    async def test_checked_claim_failed_balance_cannot_be_attributed_in_answer_integration(self):
        tools, context = self.fake_tools({"lookup_employee_profile": {"employee": {"employee_id": "E003"}},
                                          "search_policy_documents": {"sources": [SOURCE]},
                                          "check_pto_balance": {"error": "calendar_unavailable"}})
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E003"}),
                                               call("search_policy_documents", {"query": "PTO"}, "2"),
                                               call("check_pto_balance", {"employee_id": "E003", "start_date": "2027-01-04",
                                                                          "end_date": "2027-01-05"}, "3")]),
            AIMessage(content=json.dumps({"status": "ok", "answer": f"Manager approval is required. [{CID}]", "citations": [CID]})),
        ], checks=[checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}],
                                 [{"text": "The balance is sufficient.", "tool_name": "check_pto_balance"}])])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
            result = await agent.answer("Check PTO on the requested dates", "E003", model=model)
        self.assertEqual(result["status"], "unsupported")
        self.assertEqual(result["citations"], [])
        self.assertEqual(len(model.check_seen), 1)
        self.assertEqual(result["trace"][-1], {"type": "validation_error", "error": "invalid_payload"})
        current.assert_awaited_once_with([CID])
        tools["check_pto_balance"].ainvoke.assert_awaited_once()

    async def test_checked_claim_raw_tool_call_is_rejected_before_rendering_valid_claim_json(self):
        tools, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
        checked = checked_claims([{"text": "Manager approval is required.", "source_ids": [CID]}])
        checked.tool_calls = [call("draft_hr_email", {"employee_id": "E003", "subject": "Unrequested", "body": "Do not execute"})]
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO"})]),
            AIMessage(content=json.dumps({"status": "ok", "answer": f"Manager approval is required. [{CID}]", "citations": [CID]})),
        ], checks=[checked])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current, \
                patch.object(agent, "render_checked", wraps=agent.render_checked) as render:
            result = await agent.answer("What approval is needed?", "E003", model=model)
        self.assertEqual(result["status"], "unsupported")
        self.assertEqual(result["citations"], [])
        self.assertEqual(result["trace"][-1], {"type": "validation_error", "error": "invalid_payload"})
        self.assertFalse(any(event.get("type") == "final" and event.get("status") == "ok" for event in result["trace"]))
        render.assert_not_called()
        tools["draft_hr_email"].ainvoke.assert_not_awaited()
        current.assert_awaited_once_with([CID])

    async def test_clarification_and_out_of_scope_refusal_skip_the_evidence_check(self):
        for status, question in (("clarification", "Can I take PTO?"),
                                 ("unsupported", "Predict an exact stock price.")):
            with self.subTest(status=status):
                tools, context = self.fake_tools({})
                model = ScriptedModel([AIMessage(content=json.dumps({"status": status, "answer": "Which dates?",
                                                                    "citations": []}))])
                with context:
                    result = await agent.answer(question, None, model=model)
                self.assertEqual(result["status"], status)
                self.assertEqual(len(model.seen), 1)
                self.assertEqual(model.check_seen, [])
                for tool in tools.values():
                    tool.ainvoke.assert_not_awaited()

    async def test_second_invalid_paragraph_response_still_fails_closed(self):
        _, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
        invalid = AIMessage(content=json.dumps({"status": "ok", "answer": f"Uncited heading\n\nRule. [{CID}]",
                                               "citations": [CID]}))
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO"})]),
            invalid,
        ], checks=[invalid, checked_claims([{"text": "Rule.", "source_ids": [CID]}])])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
            result = await agent.answer("What is the rule?", None, model=model)
        self.assertEqual(result["status"], "unsupported")
        self.assertEqual(result["citations"], [])
        self.assertEqual(len(model.seen), 3)
        self.assertEqual(len(model.check_seen), 1)
        self.assertEqual([event["error"] for event in result["trace"] if event["type"] == "validation_error"],
                         ["uncited_paragraph", "invalid_payload"])
        current.assert_awaited_once_with([CID])

    async def test_forged_citation_or_stale_version_does_not_get_a_repair_turn(self):
        unknown = "c_" + "b" * 20
        for cited_id, uncited, expected in ((unknown, False, "unsupported"), (CID, False, "unavailable"),
                                           (CID, True, "unavailable")):
            with self.subTest(cited_id=cited_id, uncited=uncited):
                _, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
                text = ("Uncited heading\n\n" if uncited else "") + f"Rule. [{cited_id}]"
                model = ScriptedModel([
                    AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO"})]),
                    AIMessage(content=json.dumps({"status": "ok", "answer": text, "citations": [cited_id]})),
                ], checks=[checked_claims([{"text": "Rule.", "source_ids": [CID]}])])
                with context, patch.object(agent, "sources_current", AsyncMock(return_value=False)) as current:
                    result = await agent.answer("What is the rule?", None, model=model)
                self.assertEqual(result["status"], expected)
                self.assertEqual(result["citations"], [])
                self.assertEqual(len(model.seen), 2)
                self.assertEqual(model.check_seen, [])
                self.assertFalse(any(event.get("type") == "final" and event.get("status") == "ok"
                                     for event in result["trace"]))
                if cited_id == unknown:
                    self.assertEqual(result["trace"][-1]["error"], "citation_set")
                    current.assert_not_awaited()
                else:
                    current.assert_awaited_once_with([CID])

    async def test_format_repair_does_not_reset_the_eight_tool_counter(self):
        values = {"lookup_employee_profile": {"employee": {"employee_id": "E003"}},
                  "search_policy_documents": {"sources": [SOURCE]}}
        tools, context = self.fake_tools(values)
        first_calls = [call("lookup_employee_profile", {"employee_id": "E003"}, str(i)) for i in range(7)]
        first_calls.append(call("search_policy_documents", {"query": "PTO"}, "7"))
        model = ScriptedModel([
            AIMessage(content="", tool_calls=first_calls),
            AIMessage(content=json.dumps({"status": "ok", "answer": f"Heading\n\nRule. [{CID}]", "citations": [CID]})),
        ], checks=[AIMessage(content="", tool_calls=[call("get_policy_section", {"source_id": CID}, "8")])])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)):
            result = await agent.answer("Check my PTO requirements", "E003", model=model)
        self.assertEqual(result["status"], "limit")
        self.assertEqual([event["number"] for event in result["trace"] if event["type"] == "tool_call"], list(range(1, 9)))
        self.assertEqual(len(model.seen), 3)
        self.assertEqual(len(model.check_seen), 1)
        self.assertEqual(tools["lookup_employee_profile"].ainvoke.await_count, 7)
        tools["search_policy_documents"].ainvoke.assert_awaited_once()
        tools["get_policy_section"].ainvoke.assert_not_awaited()

    async def test_format_repair_cannot_execute_an_unrequested_draft_or_start_another_turn(self):
        tools, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]},
                                          "draft_hr_email": {"draft_only": True, "sent": False}})
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO approval"})]),
            AIMessage(content=json.dumps({"status": "ok", "answer": f"PRIVATE HEADING\n\nRule. [{CID}]",
                                          "citations": [CID]})),
        ], checks=[
            AIMessage(content=json.dumps({"status": "ok", "answer": f"Rule. [{CID}]", "citations": [CID]}),
                      tool_calls=[call("draft_hr_email", {"employee_id": "E003", "subject": "Unrequested draft",
                                                          "body": "PRIVATE UNREQUESTED DRAFT"}, "2")]),
            AIMessage(content=json.dumps({"status": "ok", "answer": f"Rule. [{CID}]", "citations": [CID]})),
        ])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
            result = await agent.answer("What manager approval is required for PTO?", "E003", model=model)
        self.assertEqual(result["status"], "unsupported")
        self.assertEqual(result["citations"], [])
        self.assertEqual(len(model.seen), 3)
        self.assertEqual(len(model.check_seen), 1)
        self.assertEqual([event["name"] for event in result["trace"] if event["type"] == "tool_call"],
                         ["search_policy_documents"])
        self.assertNotIn("PRIVATE", json.dumps(result))
        tools["search_policy_documents"].ainvoke.assert_awaited_once_with({"query": "PTO approval", "jurisdiction": "CA"})
        tools["draft_hr_email"].ainvoke.assert_not_awaited()
        current.assert_awaited_once_with([CID])
        self.assertEqual(result["trace"][-1], {"type": "validation_error", "error": "invalid_payload"})

    async def test_format_repair_uses_the_original_overall_deadline(self):
        _, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
        cancelled = asyncio.Event()

        async def initial_response():
            await asyncio.sleep(0.2)
            return AIMessage(content=json.dumps({"status": "ok", "answer": f"Heading\n\nRule. [{CID}]", "citations": [CID]}))

        async def repaired_response():
            try:
                await asyncio.sleep(0.2)
            except asyncio.CancelledError:
                cancelled.set()
                raise
            return checked_claims([{"text": "Rule.", "source_ids": [CID]}])

        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO"})]),
            initial_response,
        ], checks=[repaired_response])
        with context, patch.dict(os.environ, {"AGENT_TIMEOUT_SECONDS": "0.3"}), \
                patch.object(agent, "sources_current", AsyncMock(return_value=True)):
            result = await agent.answer("What is the rule?", None, model=model)
        self.assertEqual(result["status"], "timeout")
        self.assertTrue(cancelled.is_set())
        self.assertEqual(len(model.seen), 3)
        self.assertEqual(len(model.check_seen), 1)

    async def test_external_cancellation_during_evidence_check_propagates(self):
        tools, context = self.fake_tools({"search_policy_documents": {"sources": [SOURCE]}})
        started, cancelled = asyncio.Event(), asyncio.Event()

        async def checking():
            started.set()
            try:
                await asyncio.Future()
            finally:
                cancelled.set()

        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO"})]),
            AIMessage(content=json.dumps({"status": "ok", "answer": f"Rule. [{CID}]", "citations": [CID]})),
        ], checks=[checking])
        with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)):
            task = asyncio.create_task(agent.answer("What is the rule?", None, model=model))
            await started.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertTrue(cancelled.is_set())
        self.assertEqual(len(model.seen), 3)
        self.assertEqual(len(model.check_seen), 1)
        tools["search_policy_documents"].ainvoke.assert_awaited_once()

    async def test_invented_or_uncited_answer_fails_closed(self):
        _, context = self.fake_tools({})
        model = ScriptedModel([AIMessage(content=json.dumps({"status": "ok", "answer": f"Approved. [{CID}]", "citations": [CID]}))])
        with context:
            result = await agent.answer("Approve my PTO", "E003", model=model)
        self.assertEqual(result["status"], "unsupported")
        self.assertEqual(result["citations"], [])

    async def test_tool_employee_cannot_override_selected_employee(self):
        tools, context = self.fake_tools({})
        model = ScriptedModel([AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E004"})])])
        with context:
            result = await agent.answer("Show employee", "E003", model=model)
        self.assertEqual(result["status"], "clarification")
        tools["lookup_employee_profile"].ainvoke.assert_not_awaited()

    async def test_invalid_final_payloads_do_not_publish_policy_content(self):
        valid = {"status": "ok", "answer": f"Manager approval is required. [{CID}]", "citations": [CID]}
        invalid = ["not JSON", "[]", "null"]
        invalid += [json.dumps({key: value for key, value in valid.items() if key != missing})
                    for missing in valid]
        invalid += [json.dumps(dict(valid, **{key: value})) for key, values in {
            "status": ["approved", None, 1],
            "answer": ["", None, 1, [], "x" * 8001],
            "citations": [None, CID, {}, {CID: "unexpected mapping"}, [None], [1]],
        }.items() for value in values]
        invalid += [json.dumps({"status": "clarification", "answer": "?" * 8001, "citations": []})]
        for content in invalid:
            with self.subTest(content=content[:100]), patch.object(agent, "sources_current", AsyncMock()) as current:
                result = await agent.finish(SimpleNamespace(content=content), {CID: SOURCE}, [], "E003")
                self.assertEqual(result["status"], "unsupported")
                self.assertEqual(result["citations"], [])
                self.assertEqual(result["snippets"], [])
                current.assert_not_awaited()

    async def test_validation_trace_codes_explain_rejection_without_model_content(self):
        private = "PRIVATE GENERATED TEXT"
        valid = {"status": "ok", "answer": f"{private} [{CID}]", "citations": [CID]}
        cases = [
            (private + " {", "invalid_json"),
            (json.dumps(dict(valid, status="approved")), "invalid_payload"),
            (json.dumps(dict(valid, citations=[CID, CID])), "citation_set"),
            (json.dumps(dict(valid, answer=private + "\n\n" + valid["answer"])), "uncited_paragraph"),
        ]
        for payload, code in cases:
            with self.subTest(code=code), patch.object(agent, "sources_current", AsyncMock()) as current:
                result = await agent.finish(AIMessage(content=payload), {CID: SOURCE}, [], "E003")
                self.assertEqual(result["status"], "unsupported")
                self.assertEqual(result["trace"], [{"type": "validation_error", "error": code}])
                saved = operational_response(result)
                self.assertEqual(saved["trace"], [{"error": code}])
                self.assertEqual(result["citations"], [])
                self.assertEqual(result["snippets"], [])
                self.assertNotIn(private, json.dumps(result))
                self.assertNotIn(private, json.dumps(saved))
                current.assert_not_awaited()

    async def test_invalid_citation_sets_and_uncited_paragraphs_fail_closed(self):
        unknown = "c_" + "b" * 20
        cases = [
            (f"Approval required. [{CID}]", [CID, CID]),
            (f"Approval required. [{unknown}]", [unknown]),
            (f"Approval required. [{CID}]", [unknown]),
            ("Approval required without a marker.", [CID]),
            (f"Approval required. [{CID}]\n\nAn unsupported second paragraph.", [CID]),
            (" \n\n ", []),
        ]
        for text, ids in cases:
            with self.subTest(text=text, ids=ids), patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
                content = json.dumps({"status": "ok", "answer": text, "citations": ids})
                result = await agent.finish(AIMessage(content=content), {CID: SOURCE}, [], "E003")
                self.assertEqual(result["status"], "unsupported")
                self.assertEqual(result["citations"], [])
                current.assert_not_awaited()

    async def test_grouped_citations_keep_both_sources_and_reject_unknown_or_undeclared_ids(self):
        second = "c_" + "b" * 20
        text = f"Policy requirements. [{CID}] Further requirements. [{CID}, {second}]"
        for retrieved, declared in ((True, [CID, second]), (False, [CID]), (True, [CID])):
            evidence = {CID: SOURCE}
            if retrieved:
                evidence[second] = dict(SOURCE, id=second, snippet="Second retrieved evidence")
            payload = json.dumps({"status": "ok", "answer": text, "citations": declared})
            with self.subTest(second_retrieved=retrieved, declared=declared), patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
                result = await agent.finish(AIMessage(content=payload), evidence, [], "E003")
                if retrieved and second in declared:
                    self.assertEqual(result["status"], "ok")
                    self.assertEqual([item["id"] for item in result["citations"]], [CID, second])
                    self.assertEqual(result["snippets"], [{"id": CID, "text": SOURCE["snippet"]},
                                                          {"id": second, "text": "Second retrieved evidence"}])
                    self.assertEqual(result["answer"], text.replace(f"[{CID}, {second}]", f"[{CID}] [{second}]"))
                    current.assert_awaited_once_with([CID, second])
                else:
                    self.assertEqual(result["status"], "unsupported")
                    self.assertEqual(result["citations"], [])
                    self.assertEqual(result["trace"][-1]["error"], "citation_set")
                    current.assert_not_awaited()

    async def test_valid_text_blocks_and_fenced_json_preserve_evidence(self):
        text = f"Manager approval is required. [{CID}]"
        payload = json.dumps({"status": "ok", "answer": text, "citations": [CID]})
        split = payload.index('"answer"')
        contents = [
            "```json\n" + payload + "\n```",
            [{"type": "text", "text": payload[:split]},
             {"type": "reasoning", "text": "PRIVATE INTERNAL CONTENT"},
             "ignored non-text block", {"type": "text"},
             {"type": "text", "text": payload[split:]}],
        ]
        for content in contents:
            with self.subTest(content=content), patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
                result = await agent.finish(AIMessage(content=content), {CID: SOURCE}, [], "E003")
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["answer"], text)
                self.assertEqual([item["id"] for item in result["citations"]], [CID])
                self.assertEqual(result["snippets"], [{"id": CID, "text": SOURCE["snippet"]}])
                self.assertNotIn("text", result["citations"][0])
                self.assertNotIn("PRIVATE INTERNAL CONTENT", json.dumps(result))
                current.assert_awaited_once_with([CID])

    async def test_public_json_text_blocks_can_split_inside_string_and_escape(self):
        text = f'Manager approval is "required". [{CID}]'
        payload = json.dumps({"status": "ok", "answer": text, "citations": [CID]})
        for split in (payload.index("approval") + 3, payload.index('\\"') + 1):
            content = [{"type": "text", "text": payload[:split]},
                       {"type": "thinking", "thinking": "PRIVATE INTERNAL CONTENT"},
                       "ignored non-text block", {"type": "text", "text": payload[split:]}]
            with self.subTest(split=split), patch.object(agent, "sources_current", AsyncMock(return_value=True)) as current:
                result = await agent.finish(AIMessage(content=content), {CID: SOURCE}, [], "E003")
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["answer"], text)
                self.assertEqual([item["id"] for item in result["citations"]], [CID])
                self.assertNotIn("PRIVATE INTERNAL CONTENT", json.dumps(result))
                current.assert_awaited_once_with([CID])

    async def test_clarification_content_length_accepts_exact_limits(self):
        for length in (1, 8000):
            with self.subTest(length=length), patch.object(agent, "sources_current", AsyncMock()) as current:
                text = "?" * length
                payload = json.dumps({"status": "clarification", "answer": text, "citations": []})
                result = await agent.finish(AIMessage(content=payload), {}, [], None)
                self.assertEqual(result["status"], "clarification")
                self.assertEqual(result["answer"], text)
                self.assertEqual(result["citations"], [])
                self.assertEqual(result["trace"][-1]["type"], "final")
                self.assertEqual(result["trace"][-1]["status"], "clarification")
                self.assertTrue(result["trace"][-1]["basis"])
                current.assert_not_awaited()

    async def test_clarification_removes_single_and_grouped_orphan_citations(self):
        second = "c_" + "b" * 20
        for marker in (f"[{CID}]", f"[{CID}, {second}]", f"[{CID}] [{second}]"):
            with self.subTest(marker=marker), patch.object(agent, "sources_current", AsyncMock()) as current:
                payload = json.dumps({"status": "clarification", "answer": f"Which employee and exact dates? {marker}",
                                      "citations": [CID, second]})
                result = await agent.finish(AIMessage(content=payload), {}, [], None)
                self.assertEqual(result["status"], "clarification")
                self.assertEqual(result["answer"], "Which employee and exact dates?")
                self.assertEqual(result["citations"], [])
                self.assertEqual(result["snippets"], [])
                current.assert_not_awaited()

    async def test_marker_only_clarification_is_not_published_as_empty_question(self):
        for text in (f"[{CID}]", f"**[{CID}]**", f"([{CID}])", f"`[{CID}]`",
                     f"[{CID}, invalid]", f"Which dates? [{CID}, invalid]"):
            with self.subTest(text=text):
                payload = json.dumps({"status": "clarification", "answer": text, "citations": [CID]})
                result = await agent.finish(AIMessage(content=payload), {}, [], None)
                self.assertEqual(result["status"], "unsupported")
                self.assertEqual(result["trace"], [{"type": "validation_error", "error": "invalid_payload"}])
                self.assertEqual(result["citations"], [])

    async def test_explicit_unsupported_answer_records_escalation(self):
        payload = json.dumps({"status": "unsupported", "answer": "Unverified model wording", "citations": []})
        with patch.object(agent, "sources_current", AsyncMock()) as current:
            result = await agent.finish(AIMessage(content=payload), {}, [], "E003")
        self.assertEqual(result["status"], "unsupported")
        self.assertEqual(result["trace"][-1]["status"], "unsupported")
        self.assertEqual(result["trace"][-1]["type"], "final")
        self.assertTrue(result["trace"][-1]["basis"])
        self.assertNotIn("Unverified model wording", result["answer"])
        self.assertEqual(result["citations"], [])
        current.assert_not_awaited()

    async def test_stale_source_version_cannot_be_published(self):
        payload = json.dumps({"status": "ok", "answer": f"Manager approval. [{CID}]", "citations": [CID]})
        with patch.object(agent, "sources_current", AsyncMock(return_value=False)) as current:
            result = await agent.finish(AIMessage(content=payload), {CID: SOURCE}, [], "E003")
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["citations"], [])
        self.assertEqual(result["snippets"], [])
        current.assert_awaited_once_with([CID])

    async def test_invalid_user_input_never_opens_mcp_or_calls_model(self):
        cases = [(question, "E003") for question in (None, 123, [], "", " \n\t ", "x" * 2001)]
        cases += [("PTO?", employee) for employee in (123, [], "", "e003", "E_003", "E003\n", "A" * 33)]
        for question, employee in cases:
            with self.subTest(question=repr(question)[:50], employee=employee):
                model = ScriptedModel([])
                with patch.object(agent, "mcp_tools") as opened:
                    result = await agent.answer(question, employee, model=model)
                self.assertEqual(result["status"], "clarification")
                opened.assert_not_called()
                self.assertEqual(model.seen, [])

    async def test_valid_question_and_employee_boundaries_reach_model(self):
        for question, employee in [("?", None), ("x" * 2000, "A" * 32), (" PTO? ", "A")]:
            with self.subTest(length=len(question), employee=employee):
                _, context = self.fake_tools({})
                model = ScriptedModel([AIMessage(content=json.dumps({"status": "clarification", "answer": "?", "citations": []}))])
                with context:
                    result = await agent.answer(question, employee, model=model)
                self.assertEqual(result["status"], "clarification")
                self.assertEqual(len(model.seen), 1)
                self.assertIsInstance(model.seen[0][-1], HumanMessage)
                self.assertEqual(model.seen[0][-1].content, question.strip())
                self.assertIn(f"\nSelected employee: {employee or 'none'}.", model.seen[0][0].content)

    async def test_every_employee_tool_requires_matching_selected_employee(self):
        for name in agent.EMPLOYEE_TOOLS:
            for selected, arguments in [(None, {"employee_id": "E003"}),
                                        (None, {}), ("E003", {"employee_id": "E004"}), ("E003", {"employee_id": None})]:
                with self.subTest(tool=name, selected=selected, arguments=arguments):
                    tools, context = self.fake_tools({})
                    model = ScriptedModel([AIMessage(content="", tool_calls=[call(name, arguments)])])
                    with context:
                        result = await agent.answer("Check my request", selected, model=model)
                    self.assertEqual(result["status"], "clarification")
                    for tool in tools.values():
                        tool.ainvoke.assert_not_awaited()

    async def test_unknown_employee_stops_followup_tools(self):
        tools, context = self.fake_tools({"lookup_employee_profile": {"error": "unknown_employee"}})
        model = ScriptedModel([AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E999"}), call("check_pto_balance", {"employee_id": "E999"}, "2")])])
        with context:
            result = await agent.answer("Check PTO", "E999", model=model)
        self.assertEqual(result["status"], "clarification")
        tools["lookup_employee_profile"].ainvoke.assert_awaited_once_with({"employee_id": "E999"})
        tools["check_pto_balance"].ainvoke.assert_not_awaited()
        self.assertEqual(len(model.seen), 1)

    async def test_unknown_tool_or_malformed_arguments_never_execute(self):
        for name, arguments in [("send_real_email", {}), ("search_policy_documents", []),
                                ("search_policy_documents", None)]:
            with self.subTest(tool=name, arguments=arguments):
                tools, context = self.fake_tools({})
                # A malformed adapter response must not cross the tool boundary.
                message = SimpleNamespace(tool_calls=[{"name": name, "args": arguments, "id": "1"}], content="")
                with context:
                    result = await agent.answer("Check policy", "E003", model=ScriptedModel([message]))
                self.assertEqual(result["status"], "unavailable")
                for tool in tools.values():
                    tool.ainvoke.assert_not_awaited()

    async def test_structured_tool_results_reach_model_as_evidence(self):
        payload = {"sources": [SOURCE]}
        encoded = json.dumps(payload)
        for value in (payload, encoded, [{"type": "text", "text": encoded}], ToolMessage(content=encoded, tool_call_id="1")):
            with self.subTest(kind=type(value).__name__):
                tools, context = self.fake_tools({"search_policy_documents": value})
                final = AIMessage(content=json.dumps({"status": "ok", "answer": f"Manager approval. [{CID}]", "citations": [CID]}))
                model = ScriptedModel([AIMessage(content="", tool_calls=[call("search_policy_documents", {"query": "PTO"})]),
                                       final], checks=[checked_claims([{"text": "Manager approval.", "source_ids": [CID]}])])
                with context, patch.object(agent, "sources_current", AsyncMock(return_value=True)):
                    result = await agent.answer("What approval is needed?", None, model=model)
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["citations"][0]["id"], CID)
                self.assertIsInstance(model.bound_seen[-1][-1], ToolMessage)
                self.assertEqual(json.loads(model.bound_seen[-1][-1].content), payload)
                tools["search_policy_documents"].ainvoke.assert_awaited_once_with({"query": "PTO"})

    async def test_tool_errors_stop_except_explicit_recoverable_errors(self):
        for value, expected, model_calls in [("not JSON", "unavailable", 1), (None, "unavailable", 1),
                                             (123, "unavailable", 1), ("123", "unavailable", 1),
                                             ({"error": "backend_failure"}, "unavailable", 1),
                                             ({"error": "section_not_found"}, "clarification", 2),
                                             ({"error": "calendar_unavailable"}, "clarification", 2)]:
            with self.subTest(value=value):
                tools, context = self.fake_tools({"get_policy_section": value})
                model = ScriptedModel([AIMessage(content="", tool_calls=[call("get_policy_section", {"source_id": CID})]),
                                       AIMessage(content=json.dumps({"status": "clarification", "answer": "Which policy details?", "citations": []}))])
                with context:
                    result = await agent.answer("Read the policy", None, model=model)
                self.assertEqual(result["status"], expected)
                self.assertEqual(len(model.seen), model_calls)
                tools["get_policy_section"].ainvoke.assert_awaited_once()

    async def test_repeated_round_trips_share_the_total_tool_limit(self):
        for maximum in (2, 8):
            with self.subTest(maximum=maximum):
                tools, context = self.fake_tools({"lookup_employee_profile": {"employee": {"employee_id": "E003"}}})
                messages = [AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E003"}, str(i))]) for i in range(maximum + 1)]
                model = ScriptedModel(messages)
                with context, patch.dict(os.environ, {"AGENT_MAX_TOOL_CALLS": str(maximum)}):
                    result = await agent.answer("Check profile", "E003", model=model)
                self.assertEqual(result["status"], "limit")
                self.assertEqual(tools["lookup_employee_profile"].ainvoke.await_count, maximum)
                self.assertEqual(len(model.seen), maximum + 1)

    async def test_provider_and_tool_errors_fail_without_followup_or_secret_details(self):
        async def failed_provider():
            raise RuntimeError("PRIVATE PROVIDER DETAIL")

        for failure in ("provider", "tool"):
            with self.subTest(failure=failure):
                tools, context = self.fake_tools({})
                if failure == "provider":
                    model = ScriptedModel([failed_provider])
                else:
                    tools["lookup_employee_profile"].ainvoke.side_effect = RuntimeError("PRIVATE PROVIDER DETAIL")
                    model = ScriptedModel([AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E003"}), call("check_pto_balance", {"employee_id": "E003"}, "2")])])
                with context:
                    result = await agent.answer("Check request", "E003", model=model)
                self.assertEqual(result["status"], "unavailable")
                self.assertEqual(result["trace"][-1], {"type": "error", "error": "RuntimeError"})
                self.assertNotIn("PRIVATE PROVIDER DETAIL", json.dumps(result))
                self.assertEqual(len(model.seen), 1)
                tools["check_pto_balance"].ainvoke.assert_not_awaited()

    async def test_nested_exception_diagnostics_keep_types_and_status_without_private_messages(self):
        class ServiceUnavailable(Exception):
            code = 503

        async def failed_provider():
            wrapped = RuntimeError("PRIVATE WRAPPED MESSAGE")
            wrapped.__cause__ = ServiceUnavailable("PRIVATE CAUSE TOKEN")
            raise ExceptionGroup("PRIVATE GROUP MESSAGE", [
                RuntimeError("PRIVATE PROVIDER DETAIL"),
                ExceptionGroup("PRIVATE NESTED MESSAGE", [ServiceUnavailable("PRIVATE TOKEN")]),
                wrapped,
            ])

        tools, context = self.fake_tools({})
        with context:
            result = await agent.answer("Read the policy", None, model=ScriptedModel([failed_provider]))
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["trace"][-1], {
            "type": "error", "error": "ExceptionGroup",
            "causes": [{"error": "RuntimeError"}, {"error": "ServiceUnavailable", "status_code": 503},
                       {"error": "RuntimeError", "cause_error": "ServiceUnavailable", "status_code": 503}],
        })
        self.assertNotIn("PRIVATE", json.dumps(result))
        for tool in tools.values():
            tool.ainvoke.assert_not_awaited()

    def test_exception_diagnostics_accept_only_valid_integer_http_status_codes(self):
        for code, expected in ((100, {"status_code": 100}), (599, {"status_code": 599}),
                               (99, {}), (600, {}), ("503", {}), (True, {})):
            with self.subTest(code=code):
                error = RuntimeError("PRIVATE PROVIDER DETAIL")
                error.code = code
                self.assertEqual(agent.exception_causes(error), [{"error": "RuntimeError", **expected}])

    async def test_external_cancellation_propagates_instead_of_returning_an_answer(self):
        started, cancelled = asyncio.Event(), asyncio.Event()

        async def waiting_provider():
            started.set()
            try:
                await asyncio.Future()
            finally:
                cancelled.set()

        tools, context = self.fake_tools({})
        with context:
            task = asyncio.create_task(agent.answer("Check request", "E003", model=ScriptedModel([waiting_provider])))
            await started.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertTrue(cancelled.is_set())
        for tool in tools.values():
            tool.ainvoke.assert_not_awaited()

    async def test_history_is_bounded_and_keeps_user_assistant_roles(self):
        _, context = self.fake_tools({})
        history = [{"role": "user" if i % 2 else "assistant", "content": str(i) + "x" * 2100} for i in range(10)]
        history += ["not a history object", {"role": "user", "content": None}]
        model = ScriptedModel([AIMessage(content=json.dumps({"status": "clarification", "answer": "?", "citations": []}))])
        with context:
            await agent.answer("Current question", "E003", history, model=model)
        sent = model.seen[0][1:-1]
        expected = history[-8:-2]
        self.assertEqual(len(sent), len(expected))
        for message, original in zip(sent, expected):
            self.assertIsInstance(message, HumanMessage if original["role"] == "user" else AIMessage)
            self.assertEqual(message.content, original["content"][:2000])

    async def test_real_mcp_discovery_and_structured_lookup(self):
        async with agent.mcp_tools() as tools:
            self.assertEqual(set(tools), agent.TOOL_NAMES)
            result = agent.tool_result(await tools["lookup_employee_profile"].ainvoke({"employee_id": "E003"}))
            self.assertEqual(result["employee"]["name"], "Maya Ellis")

    async def test_agent_invokes_real_mcp_with_injected_chat_model(self):
        model = ScriptedModel([
            AIMessage(content="", tool_calls=[call("lookup_employee_profile", {"employee_id": "E003"})]),
            AIMessage(content=json.dumps({"status": "clarification", "answer": "What exact dates do you want?", "citations": []})),
        ], checks=[checked_claims([], status="clarification", answer="What exact dates do you want?")])
        result = await agent.answer("Can I take time off?", "E003", model=model)
        self.assertEqual(result["status"], "clarification")
        event = next(event for event in result["trace"] if event["type"] == "tool_call")
        self.assertEqual(event["result"]["employee"]["name"], "Maya Ellis")
        self.assertEqual(len(model.check_seen), 1)


if __name__ == "__main__":
    unittest.main()
