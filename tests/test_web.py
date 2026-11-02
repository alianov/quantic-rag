import asyncio
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient
from quantic import web

ROSTER = [{"employee_id": "E001", "name": "Example One"}, {"employee_id": "E002", "name": "Example Two"}]
RESULT = {"answer": "Five days remain [c1].", "citations": [{"id": "c1", "document_id": "PTO", "title": "PTO", "snippet": "Manager approval is required."}],
          "snippets": [{"id": "c1", "snippet": "Manager approval is required."}],
          "trace": [{"tool": "check_pto_balance", "arguments": {"employee_id": "E001"}, "result": {"available_days": 5}}], "status": "ok"}


async def fake_answer(question, employee_id, history=None):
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
        event = json.loads(response.text.removeprefix("data: ").strip())
        self.assertEqual(event["textResponse"], RESULT["answer"])
        self.assertTrue(event["close"])
        state = self.client.get("/api/chat/state/" + self.sid).json()
        self.assertEqual(state["result"]["citations"], RESULT["citations"])
        self.assertEqual(state["result"]["trace"], RESULT["trace"])
        self.assertEqual(self.client.get("/api/chat/embed/quantic-chat/" + self.sid).json()["history"][0]["role"], "user")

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
        for origin in ("https://evil.invalid", "null", ""):
            response = self.client.post("/api/chat", headers={"Origin": origin}, json={"message": "PTO?", "session_id": self.sid})
            self.assertEqual(response.status_code, 403)
        for message in ("", "x" * 4001, 123):
            response = self.client.post("/api/chat", headers=self.headers, json={"message": message, "session_id": self.sid})
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.post("/api/chat", headers=self.headers, content="x" * 17000).status_code, 413)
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


class SessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        web.sessions.clear()
        self.roster = patch.object(web, "employees", return_value=ROSTER)
        self.roster.start(); self.addCleanup(self.roster.stop)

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
