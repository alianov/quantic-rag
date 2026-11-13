import asyncio
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import ANY, patch
from uuid import uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.requests import ClientDisconnect
from quantic import web

ROSTER = [{"employee_id": "E001", "name": "Example One"}, {"employee_id": "E002", "name": "Example Two"}]
RESULT = {"answer": "Five days remain [c1].", "citations": [{"id": "c1", "document_id": "PTO", "title": "PTO", "snippet": "Manager approval is required."}],
          "snippets": [{"id": "c1", "snippet": "Manager approval is required."}],
          "trace": [{"tool": "check_pto_balance", "arguments": {"employee_id": "E001"}, "result": {"available_days": 5}}], "status": "ok"}
DISPLAY = "Five days remain [c1].\n\n### Sources\n\n**PTO**\n\n[PTO](/api/policies/PTO)\n\n> Manager approval is required\\."


async def fake_answer(question, employee_id, history=None, *, on_draft=None):
    return RESULT.copy()


class WebTests(unittest.TestCase):
    def setUp(self):
        web.sessions.clear()
        self.env = patch.dict(os.environ, {"APP_ENV": "local"})
        self.roster = patch.object(web, "employees", return_value=ROSTER)
        self.answer = patch.object(web.agent, "answer", side_effect=fake_answer)
        self.env.start(); self.roster.start(); self.answer_mock = self.answer.start()
        self.addCleanup(self.env.stop); self.addCleanup(self.roster.stop); self.addCleanup(self.answer.stop)
        self.client = TestClient(web.app, base_url="http://127.0.0.1", client=("127.0.0.1", 50000))
        self.sid = str(uuid4())
        self.headers = {"Origin": "http://127.0.0.1"}

    def test_app_starts_and_widget_adapter_returns_answer_and_evidence(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("HR policy assistant", page.text)
        response = self.client.post("/api/chat/embed/quantic-chat/stream-chat", headers=self.headers,
                                    json={"message": "Can I take Friday off?", "sessionId": self.sid})
        self.assertEqual(response.status_code, 200)
        events = [json.loads(frame.removeprefix("data: ")) for frame in response.text.strip().split("\n\n")]
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0], {"uuid": events[1]["uuid"], "type": "textResponseChunk",
                                     "textResponse": "**Draft · checking sources**\n\n", "sources": [], "close": False})
        event = events[1]
        self.assertEqual(event["type"], "textResponse")
        self.assertEqual(event["textResponse"], DISPLAY)
        self.assertTrue(event["close"])
        self.assertEqual(response.headers["cache-control"], "no-store, no-transform")
        self.assertEqual(response.headers["x-accel-buffering"], "no")
        state_response = self.client.get("/api/chat/state/" + self.sid)
        self.assertEqual(state_response.headers["cache-control"], "no-store")
        state = state_response.json()
        self.assertEqual(state["result"]["citations"], RESULT["citations"])
        self.assertEqual(state["result"]["trace"], RESULT["trace"])
        self.assertEqual(self.client.get("/api/chat/embed/quantic-chat/" + self.sid).json()["history"],
                         [{"role": "user", "content": "Can I take Friday off?"},
                          {"role": "assistant", "content": DISPLAY}])

    def test_employee_list_exposes_work_state_for_selection_without_balance(self):
        with patch.object(web, "employees", return_value=[{
            "employee_id": "E003", "name": "Maya", "work_state": "CA", "pto_balance_days": 12,
        }]):
            result = self.client.get("/api/employees")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"employees": [{"employee_id": "E003", "name": "Maya", "work_state": "CA"}]})

    def test_sources_stay_with_each_reply_and_out_of_model_history(self):
        second = {**RESULT, "answer": "Use company equipment [c2].", "citations": [{
            "id": "c2", "document_id": "POL/SEC", "title": "Security", "section": "4. Devices",
            "page_start": 2, "snippet": "Use the company laptop.", "url": "https://untrusted.invalid/source",
        }]}
        self.answer_mock.side_effect = [RESULT.copy(), second]
        for message in ("PTO?", "Equipment?"):
            self.client.post("/api/chat/embed/quantic-chat/stream-chat", headers=self.headers,
                             json={"message": message, "sessionId": self.sid})
        expected_second = ("Use company equipment [c2].\n\n### Sources\n\n**Security**\n\n"
                           "[POL\\/SEC · 4\\. Devices · page 2](/api/policies/POL%2FSEC#page=2)\n\n"
                           "> Use the company laptop\\.")
        entries = self.client.get("/api/chat/embed/quantic-chat/" + self.sid).json()["history"]
        self.assertEqual(entries, [{"role": "user", "content": "PTO?"},
                                   {"role": "assistant", "content": DISPLAY},
                                   {"role": "user", "content": "Equipment?"},
                                   {"role": "assistant", "content": expected_second}])
        raw_history = self.answer_mock.call_args_list[1].kwargs["history"]
        self.assertEqual(raw_history[1]["content"], RESULT["answer"])
        self.assertEqual(raw_history[1]["citations"], RESULT["citations"])
        self.assertEqual(next(iter(web.sessions.values())).history[1]["content"], RESULT["answer"])
        self.assertEqual(self.client.get("/api/chat/state/" + self.sid).json()["result"], second)
        self.assertEqual(self.client.delete("/api/chat/embed/quantic-chat/" + self.sid,
                                           headers=self.headers).json(), {"success": True})
        self.assertEqual(self.client.get("/api/chat/embed/quantic-chat/" + self.sid).json(), {"history": []})

    def test_source_display_escapes_untrusted_markdown_and_uses_internal_links(self):
        citation = {"document_id": "PTO](https://evil.invalid)",
                    "title": "[Title](https://evil.invalid)\n<img src=x>",
                    "section": "# Rules", "page_start": True,
                    "snippet": "![image](https://evil.invalid)\n<script>alert(1)</script>\n### Fake heading",
                    "url": "javascript:unsafe()"}
        expected = ("Answer.\n\n### Sources\n\n"
                    "**\\[Title\\]\\(https\\:\\/\\/evil\\.invalid\\) \\<img src\\=x\\>**\n\n"
                    "[PTO\\]\\(https\\:\\/\\/evil\\.invalid\\) · \\# Rules]"
                    "(/api/policies/PTO%5D%28https%3A%2F%2Fevil.invalid%29)\n\n"
                    "> \\!\\[image\\]\\(https\\:\\/\\/evil\\.invalid\\)\n"
                    "> \\<script\\>alert\\(1\\)\\<\\/script\\>\n> \\#\\#\\# Fake heading")
        self.assertEqual(web.widget_text("Answer.", [citation]), expected)
        self.assertEqual(web.widget_text("Clarify dates.", []), "Clarify dates.")
        self.assertEqual(web.widget_text("No evidence.", [None, "invalid", {"document_id": None}]), "No evidence.")

    def test_employee_change_clears_history_and_invalid_ids_are_rejected(self):
        self.client.post("/api/chat", headers=self.headers, json={"message": "PTO?", "session_id": self.sid})
        response = self.client.post("/api/chat/session/" + self.sid, headers=self.headers, json={"employee_id": "E002"})
        self.assertEqual(response.json()["employee_id"], "E002")
        self.assertEqual(self.client.get("/api/chat/embed/quantic-chat/" + self.sid).json(), {"history": []})
        self.assertEqual(self.client.get("/api/chat/state/" + self.sid).json()["result"], {})
        invalid = self.client.post("/api/chat", headers=self.headers, json={"message": "PTO?", "session_id": self.sid, "employee_id": "unknown"})
        self.assertEqual(invalid.status_code, 400)
        invalid = self.client.post("/api/chat/session/" + self.sid, headers=self.headers, json={"employee_id": []})
        self.assertEqual(invalid.status_code, 400)

    def test_cross_origin_malformed_and_oversized_messages_fail(self):
        for path, key in (("/api/chat", "session_id"), ("/api/chat/embed/quantic-chat/stream-chat", "sessionId")):
            for origin in ("https://evil.invalid", "null", ""):
                response = self.client.post(path, headers={"Origin": origin}, json={"message": "PTO?", key: self.sid})
                self.assertEqual(response.status_code, 403)
            for message in ("", "x" * 4001, 123):
                response = self.client.post(path, headers=self.headers, json={"message": message, key: self.sid})
                self.assertEqual(response.status_code, 400)
            self.assertEqual(self.client.post(path, headers=self.headers, content="x" * 17000).status_code, 413)
        self.assertEqual(self.client.get("/api/chat/state/not-a-uuid").status_code, 400)
        self.assertEqual(self.answer_mock.call_count, 0)

    def test_source_html_is_plain_text_and_sandboxed(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "policy.html"
            source.write_text("<script>alert('untrusted')</script>")
            async def path(_):
                return source
            with patch("quantic.retrieval.policy_path", side_effect=path):
                response = self.client.get("/api/policies/PTO")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("text/plain"))
        self.assertEqual(response.headers["content-security-policy"], "sandbox; default-src 'none'")

    def test_health_exposes_connectivity_without_model_calls(self):
        async def health():
            return {"status": "ok", "database": True, "mcp": True, "indexed_documents": 16}
        with patch.object(web.agent, "health", side_effect=health):
            self.assertEqual(self.client.get("/health").json(), {"status": "ok", "database": True, "mcp": True, "indexed_documents": 16})
        self.assertEqual(self.answer_mock.call_count, 0)

    def test_pto_comparison_generates_in_normal_chat_with_fixed_context_and_keeps_answers(self):
        self.assertEqual(next(row["question"] for row in web.evaluation_cases() if row["id"] == "Q11"), web.PTO_COMPARISON_QUERY)
        with patch.object(web, "employees", return_value=ROSTER + [{"employee_id": "E003", "name": "Maya"}]):
            self.client.post("/api/chat/session/" + self.sid, headers=self.headers, json={"employee_id": "E003"})
            for k in (3, 6):
                self.answer_mock.return_value = RESULT.copy()
                self.answer_mock.side_effect = None
                response = self.client.post("/api/chat/embed/quantic-chat/stream-chat", headers=self.headers,
                                            json={"message": web.comparison_prompt(k), "sessionId": self.sid})
                self.assertEqual(response.status_code, 200)
                self.answer_mock.assert_awaited_with(web.PTO_COMPARISON_QUERY, "E003", history=[], retrieval_k=k, on_draft=ANY)
                events = [json.loads(frame.removeprefix("data: ")) for frame in response.text.strip().split("\n\n")]
                self.assertEqual(events[-1]["textResponse"], DISPLAY)
                result = self.client.get("/api/chat/state/" + self.sid).json()["result"]
                self.assertEqual(result["comparison"], {"retrieval_k": k, "query": web.PTO_COMPARISON_QUERY})
                self.assertEqual(result["trace"], RESULT["trace"])
            history = self.client.get("/api/chat/embed/quantic-chat/" + self.sid).json()["history"]
            self.assertEqual([row["content"] for row in history if row["role"] == "user"],
                             [web.comparison_prompt(k) for k in (3, 6)])
            self.assertEqual([row["content"] for row in history if row["role"] == "assistant"], [DISPLAY, DISPLAY])
            self.client.post("/api/chat", headers=self.headers, json={"message": "Normal follow-up", "session_id": self.sid})
            self.assertNotIn("retrieval_k", self.answer_mock.call_args.kwargs, "A comparison must not leave a pending mode")
            self.assertEqual(self.answer_mock.call_args.args, ("Normal follow-up", "E003"))

    def test_comparison_markers_are_exact_selected_employee_bound_and_keep_chat_protections(self):
        marker = web.comparison_prompt(3)
        response = self.client.post("/api/chat", headers=self.headers, json={"message": marker, "session_id": self.sid})
        self.assertEqual(response.status_code, 400)
        self.answer_mock.assert_not_called()
        self.assertEqual(next(iter(web.sessions.values())).employee_id, "E001")
        for origin in ("https://other.invalid", "null", ""):
            self.assertEqual(self.client.post("/api/chat", headers={"Origin": origin},
                                             json={"message": marker, "session_id": self.sid}).status_code, 403)
        for altered in (marker + " extra", marker.replace("3 passages", "5 passages"), " " + marker):
            self.client.post("/api/chat", headers=self.headers, json={"message": altered, "session_id": self.sid})
            self.assertNotIn("retrieval_k", self.answer_mock.call_args.kwargs)
        self.assertEqual(self.client.post("/api/demo/pto-retrieval", headers=self.headers, json={"k": 3}).status_code, 404)
        with patch.dict(os.environ, {"APP_ENV": "production", "CF_ACCESS_TEAM_DOMAIN": "test.cloudflareaccess.com", "CF_ACCESS_AUD": "test"}):
            self.assertEqual(self.client.post("/api/chat", headers=self.headers,
                                             json={"message": marker, "session_id": self.sid}).status_code, 401)

    def test_all_evaluation_cases_bind_exact_context_and_use_normal_chat(self):
        original = json.loads((web.ROOT / "evaluation/cases.json").read_text())
        catalog = self.client.get("/api/demo/evaluation-cases")
        self.assertEqual(catalog.status_code, 200)
        cases = catalog.json()["cases"]
        self.assertEqual(len(cases), 25)
        self.assertEqual(cases, [{key: row[key] for key in ("id", "question", "employee_id")} for row in original])
        self.assertTrue(all(set(row) == {"id", "question", "employee_id"} for row in cases))
        for row in cases:
            with self.subTest(case=row["id"]):
                result = self.client.post("/api/demo/evaluation-case", headers=self.headers,
                                          json={"case_id": row["id"], "session_id": self.sid})
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.json()["employee_id"], row["employee_id"])
                state = self.client.get("/api/chat/state/" + self.sid).json()
                self.assertEqual(state["employee_id"], row["employee_id"])
                self.assertEqual(state["result"], {})
                self.assertEqual(self.client.get("/api/chat/embed/quantic-chat/" + self.sid).json(), {"history": []})
                self.client.post("/api/chat", headers=self.headers, json={"message": row["question"], "session_id": self.sid})
                self.answer_mock.assert_awaited_with(row["question"], row["employee_id"], history=[])
                state = self.client.get("/api/chat/state/" + self.sid).json()
                self.assertEqual(state["result"]["trace"], RESULT["trace"])
                self.assertEqual(state["result"]["citations"], RESULT["citations"])

    def test_case_binding_rejects_arbitrary_context_unauthorized_and_busy_requests(self):
        path = "/api/demo/evaluation-case"
        body = {"case_id": "Q11", "session_id": self.sid}
        for invalid in ({**body, "case_id": "Q99"}, {**body, "employee_id": "E999"},
                        {**body, "session_id": "invalid"}, {"case_id": "Q11"}):
            self.assertEqual(self.client.post(path, headers=self.headers, json=invalid).status_code, 400)
        self.assertEqual(self.client.post(path, json=body).status_code, 403)
        with patch.dict(os.environ, {"APP_ENV": "production", "CF_ACCESS_TEAM_DOMAIN": "test.cloudflareaccess.com", "CF_ACCESS_AUD": "test"}):
            self.assertEqual(self.client.get("/api/demo/evaluation-cases").status_code, 401)
            self.assertEqual(self.client.post(path, headers=self.headers, json=body).status_code, 401)
        state = web.conversation({"sub": "local-demo"}, self.sid)
        state.history = [{"role": "user", "content": "Existing"}]
        asyncio.run(state.lock.acquire())
        try:
            self.assertEqual(self.client.post(path, headers=self.headers, json=body).status_code, 409)
            self.assertEqual(state.employee_id, "E001")
            self.assertEqual(state.history, [{"role": "user", "content": "Existing"}])
        finally:
            state.lock.release()
        self.assertEqual(self.client.post("/api/chat/session/" + self.sid, headers=self.headers,
                                         json={"employee_id": "E999"}).status_code, 400)
        self.answer_mock.assert_not_called()

    def test_health_allows_readiness_to_finish_within_its_own_budget(self):
        async def slow_health():
            await asyncio.sleep(10.05)
            return {"status": "ok", "database": True, "mcp": True, "indexed_documents": 16}

        with patch.object(web.agent, "health", side_effect=slow_health):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": True, "mcp": True,
                                           "indexed_documents": 16})
        self.assertEqual(self.answer_mock.call_count, 0)


class SessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        web.sessions.clear()
        self.roster = patch.object(web, "employees", return_value=ROSTER)
        self.roster.start(); self.addCleanup(self.roster.stop)

    def stream_request(self, sid, message="PTO?"):
        async def receive():
            return {"type": "http.request", "body": json.dumps({"sessionId": sid, "message": message}).encode(),
                    "more_body": False}
        return web.Request({"type": "http", "method": "POST", "path": "/api/chat/embed/quantic-chat/stream-chat",
                            "headers": []}, receive)

    async def test_stream_ack_precedes_verified_answer_and_only_final_enters_history(self):
        sid, user = str(uuid4()), {"sub": "stream-user"}
        finish = asyncio.Event()
        draft_ready = asyncio.Event()

        async def delayed(*args, **kwargs):
            await draft_ready.wait()
            kwargs["on_draft"]("Live draft")
            await finish.wait()
            return RESULT.copy()

        with patch.object(web.agent, "answer", side_effect=delayed) as answer:
            response = await asyncio.wait_for(web.widget_chat(self.stream_request(sid), user), 0.5)
            try:
                first = json.loads((await asyncio.wait_for(anext(response.body_iterator), 0.5)).removeprefix("data: "))
                self.assertEqual(first, {"uuid": first["uuid"], "type": "textResponseChunk",
                                         "textResponse": "**Draft · checking sources**\n\n", "sources": [], "close": False})
                self.assertFalse(finish.is_set())
                state = web.conversation(user, sid)
                self.assertTrue(state.lock.locked())
                self.assertEqual(state.history, [])
                self.assertEqual(state.result, {})
                answer.assert_awaited_once_with("PTO?", "E001", history=[], on_draft=ANY)
                draft_ready.set()
                draft = json.loads((await asyncio.wait_for(anext(response.body_iterator), 0.5)).removeprefix("data: "))
                self.assertEqual(draft, {**first, "textResponse": "Live draft"})
                self.assertEqual(state.history, [])
                self.assertEqual(state.result, {})
                self.assertFalse(finish.is_set())
                finish.set()
                final = json.loads((await asyncio.wait_for(anext(response.body_iterator), 0.5)).removeprefix("data: "))
                self.assertEqual(final, {"uuid": first["uuid"], "type": "textResponse",
                                         "textResponse": DISPLAY, "sources": [], "close": True})
                with self.assertRaises(StopAsyncIteration):
                    await anext(response.body_iterator)
                self.assertEqual(state.history, [{"role": "user", "content": "PTO?"},
                                                 {"role": "assistant", "content": RESULT["answer"],
                                                  "citations": RESULT["citations"]}])
                self.assertEqual(state.result, RESULT)
            finally:
                await response.body_iterator.aclose()

    async def test_stream_disconnect_and_failed_initial_send_cancel_and_release_lock(self):
        for disconnect in ("iterator", "send", "receive"):
            with self.subTest(disconnect=disconnect):
                sid, user, cancelled = str(uuid4()), {"sub": "stream-user"}, asyncio.Event()
                before_tasks = asyncio.all_tasks()

                async def delayed(*args, **kwargs):
                    try:
                        kwargs["on_draft"]("Live draft")
                        await asyncio.Future()
                    finally:
                        cancelled.set()

                with patch.object(web.agent, "answer", side_effect=delayed) as answer:
                    response = await asyncio.wait_for(web.widget_chat(self.stream_request(sid), user), 0.5)
                    state = web.conversation(user, sid)
                    self.assertTrue(state.lock.locked())
                    if disconnect == "send":
                        async def send(_):
                            raise OSError("Disconnected before first frame")
                        async def receive():
                            raise AssertionError("ASGI 2.4 uses send failure for disconnects")
                        with self.assertRaises(ClientDisconnect):
                            await response({"type": "http", "asgi": {"spec_version": "2.4"}}, receive, send)
                    elif disconnect == "receive":
                        async def send(_):
                            pass
                        async def receive():
                            return {"type": "http.disconnect"}
                        await response({"type": "http", "asgi": {"spec_version": "2.0"}}, receive, send)
                    else:
                        first = await asyncio.wait_for(anext(response.body_iterator), 0.5)
                        self.assertNotIn(RESULT["answer"], first)
                        draft = await asyncio.wait_for(anext(response.body_iterator), 0.5)
                        self.assertIn("Live draft", draft)
                        await response.body_iterator.aclose()
                    self.assertTrue(cancelled.is_set())
                    self.assertFalse(state.lock.locked())
                    self.assertEqual(state.history, [])
                    self.assertEqual(state.result, {})
                    answer.assert_awaited_once()
                    self.assertEqual(asyncio.all_tasks(), before_tasks)

    async def test_stream_errors_stay_before_headers_and_leave_no_start_waiter(self):
        user, sid = {"sub": "stream-user"}, str(uuid4())
        before_tasks = asyncio.all_tasks()
        with patch.object(web.agent, "answer", side_effect=fake_answer) as answer:
            for invalid_sid, message in ((sid, ""), ("not-a-uuid", "PTO?")):
                with self.subTest(session=invalid_sid, message=message), self.assertRaises(HTTPException) as caught:
                    await web.widget_chat(self.stream_request(invalid_sid, message), user)
                self.assertEqual(caught.exception.status_code, 400)
            state = web.conversation(user, sid)
            async with state.lock:
                with self.assertRaises(HTTPException) as caught:
                    await web.widget_chat(self.stream_request(sid), user)
                self.assertEqual(caught.exception.status_code, 409)
            answer.assert_not_awaited()
        self.assertEqual(asyncio.all_tasks(), before_tasks)

    async def test_cancel_before_stream_headers_cancels_answer_and_releases_session(self):
        sid, user = str(uuid4()), {"sub": "cancel-before-headers"}
        entered, cancelled = asyncio.Event(), asyncio.Event()
        before_tasks = asyncio.all_tasks()

        async def delayed(*args, **kwargs):
            entered.set()
            request_task.cancel()  # Cancel in the real scheduling window before the route returns.
            try:
                await asyncio.Future()
            finally:
                cancelled.set()

        with patch.object(web.agent, "answer", side_effect=delayed):
            request_task = asyncio.create_task(web.widget_chat(self.stream_request(sid), user))
            try:
                await asyncio.wait_for(entered.wait(), 0.5)
                done, _ = await asyncio.wait({request_task}, timeout=0.1)
                self.assertIn(request_task, done, "Cancelled request did not finish cleanup")
                with self.assertRaises(asyncio.CancelledError):
                    await request_task
                state = web.conversation(user, sid)
                self.assertTrue(cancelled.is_set())
                self.assertFalse(state.lock.locked())
                self.assertEqual(state.history, [])
                self.assertEqual(state.result, {})
                self.assertEqual(asyncio.all_tasks(), before_tasks)
            finally:
                pending = asyncio.all_tasks() - before_tasks
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)

    async def test_stream_context_change_replaces_stale_answer_without_history(self):
        for change_employee in (False, True):
            with self.subTest(change_employee=change_employee):
                sid, user, finish = str(uuid4()), {"sub": "stream-user"}, asyncio.Event()

                async def delayed(*args, **kwargs):
                    await finish.wait()
                    kwargs["on_draft"]("PRIVATE STALE DRAFT")
                    return {**RESULT, "answer": "PRIVATE STALE ANSWER"}

                with patch.object(web.agent, "answer", side_effect=delayed):
                    response = await web.widget_chat(self.stream_request(sid), user)
                    try:
                        await anext(response.body_iterator)
                        state = web.conversation(user, sid)
                        if change_employee:
                            web.set_employee(state, "E002")
                        else:
                            await web.reset(sid, user)
                        finish.set()
                        final = json.loads((await asyncio.wait_for(anext(response.body_iterator), 0.5)).removeprefix("data: "))
                        self.assertEqual(final["type"], "textResponse")
                        self.assertTrue(final["close"])
                        self.assertEqual(final["textResponse"], "The conversation changed while answering. Ask again for the selected employee.")
                        self.assertNotIn("PRIVATE", final["textResponse"])
                        self.assertEqual(state.history, [])
                        self.assertEqual(state.result, {})
                    finally:
                        await response.body_iterator.aclose()

    async def test_stream_late_failure_closes_without_publishing_exception_details(self):
        sid, user, finish = str(uuid4()), {"sub": "stream-user"}, asyncio.Event()

        async def delayed(*args, **kwargs):
            await finish.wait()
            raise RuntimeError("PRIVATE PROVIDER DETAIL")

        with patch.object(web.agent, "answer", side_effect=delayed):
            response = await web.widget_chat(self.stream_request(sid), user)
            try:
                await anext(response.body_iterator)
                finish.set()
                final = json.loads((await asyncio.wait_for(anext(response.body_iterator), 0.5)).removeprefix("data: "))
                self.assertEqual(final["type"], "textResponse")
                self.assertTrue(final["close"])
                self.assertEqual(final["sources"], [])
                self.assertEqual(final["textResponse"], "The service is temporarily unavailable. Please try again.")
                state = web.conversation(user, sid)
                self.assertEqual(state.history, [])
                self.assertEqual(state.result["status"], "unavailable")
                self.assertEqual(state.result["trace"], [{"type": "error", "error": "RuntimeError"}])
                self.assertNotIn("PRIVATE PROVIDER DETAIL", json.dumps(state.result))
            finally:
                await response.body_iterator.aclose()

    async def test_stream_finished_answer_is_not_published_after_context_changes(self):
        for change in ("reset", "employee", "evaluation_case", "expired_session", "later_reply"):
            with self.subTest(change=change):
                sid, user = str(uuid4()), {"sub": "stream-user"}
                with patch.object(web.agent, "answer", side_effect=fake_answer):
                    response = await web.widget_chat(self.stream_request(sid), user)
                    try:
                        await anext(response.body_iterator)
                        state = web.conversation(user, sid)
                        self.assertEqual(state.result, RESULT)
                        self.assertFalse(state.lock.locked())
                        if change == "reset":
                            await web.reset(sid, user)
                        elif change == "employee":
                            web.set_employee(state, "E002")
                        elif change == "evaluation_case":
                            async def receive():
                                return {"type": "http.request", "body": json.dumps({"case_id": "Q22", "session_id": sid}).encode()}
                            request = web.Request({"type": "http", "method": "POST", "path": "/api/demo/evaluation-case", "headers": []}, receive)
                            await web.bind_evaluation_case(request, user)
                        elif change == "expired_session":
                            state.touched -= 3601
                            self.assertIsNot(web.conversation(user, sid), state)
                        else:
                            await web.run_chat(user, sid, "Later question")
                        final = json.loads((await anext(response.body_iterator)).removeprefix("data: "))
                        self.assertEqual(final["type"], "textResponse")
                        self.assertTrue(final["close"])
                        self.assertEqual(final["sources"], [])
                        self.assertEqual(final["textResponse"], "The conversation changed while answering. Ask again for the selected employee.")
                        self.assertNotIn(RESULT["answer"], final["textResponse"])
                        self.assertNotIn("Sources", final["textResponse"])
                    finally:
                        await response.body_iterator.aclose()

    async def test_identity_bound_history_and_reset_during_request(self):
        sid = str(uuid4())
        with patch.object(web.agent, "answer", side_effect=fake_answer):
            await web.run_chat({"sub": "user-one"}, sid, "PTO?")
        self.assertEqual(web.conversation({"sub": "user-two"}, sid).history, [])
        started, finish = asyncio.Event(), asyncio.Event()
        async def delayed(*args, **kwargs):
            started.set(); await finish.wait(); return RESULT.copy()
        with patch.object(web.agent, "answer", side_effect=delayed):
            pending = asyncio.create_task(web.run_chat({"sub": "user-one"}, sid, "Another question"))
            await started.wait()
            with self.assertRaises(HTTPException) as caught:
                await web.run_chat({"sub": "user-one"}, sid, "Concurrent question")
            self.assertEqual(caught.exception.status_code, 409)
            await web.reset(sid, {"sub": "user-one"})
            finish.set()
            result = await pending
        self.assertEqual(result["status"], "clarification")
        self.assertEqual(web.conversation({"sub": "user-one"}, sid).history, [])
        self.assertEqual(web.conversation({"sub": "user-one"}, sid).result, {})


if __name__ == "__main__":
    unittest.main()
