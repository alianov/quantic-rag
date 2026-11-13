"""Check state boundaries, trusted selection and removal of obsolete rules."""
from contextlib import asynccontextmanager
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from langchain_core.messages import AIMessage

from quantic import agent, ingest, retrieval, tools


class HandbookScopeTests(unittest.IsolatedAsyncioTestCase):
    async def test_selected_work_state_overrides_model_destination_for_both_policy_tools(self):
        policy_tools = {name: SimpleNamespace(
            name=name, description=name, ainvoke=AsyncMock(return_value={"sources": []}),
            args_schema={"type": "object", "properties": {"jurisdiction": {"type": "string"}}, "required": []},
        ) for name in agent.POLICY_TOOLS}

        @asynccontextmanager
        async def opened():
            yield policy_tools

        model = Mock()
        cid = "c_" + "a" * 20
        model.bind_tools.return_value.ainvoke = AsyncMock(side_effect=[
            AIMessage(content="", tool_calls=[
                {"name": "search_policy_documents", "args": {"query": "vacation", "jurisdiction": "NY"}, "id": "1"},
                {"name": "get_policy_section", "args": {"source_id": cid, "jurisdiction": "NY"}, "id": "2"},
            ]),
            AIMessage(content=json.dumps({"status": "clarification", "answer": "Please confirm the dates.", "citations": []})),
        ])
        with patch.object(agent, "mcp_tools", opened):
            result = await agent.answer("I plan to travel to NY. What applies?", "E003", model=model)
        self.assertEqual(result["status"], "clarification")
        policy_tools["search_policy_documents"].ainvoke.assert_awaited_once_with({"query": "vacation", "jurisdiction": "CA"})
        policy_tools["get_policy_section"].ainvoke.assert_awaited_once_with({"source_id": cid, "jurisdiction": "CA"})
        for declaration in model.bind_tools.call_args.args[0]:
            self.assertNotIn("jurisdiction", declaration["parameters"]["properties"])

    async def test_missing_work_state_clarifies_without_model_or_quota_work(self):
        model = Mock()
        with patch.object(agent, "reserve_message", AsyncMock()) as reserve:
            result = await agent.answer("How much sick leave can I use?", "E009", model=model)
        self.assertEqual(result["status"], "clarification")
        self.assertIn("work state", result["answer"])
        model.bind_tools.assert_not_called()
        reserve.assert_not_awaited()

    async def test_unsupported_scope_is_rejected_before_database_or_embedding(self):
        with patch.object(retrieval, "embed_query", AsyncMock()) as embed, \
                patch.object(retrieval.psycopg.AsyncConnection, "connect", AsyncMock()) as connect:
            for scope in (None, "TX", "ca", "CA' OR true --", 1):
                with self.subTest(scope=scope), self.assertRaises(ValueError):
                    await retrieval.search_policy_documents("vacation", jurisdiction=scope)
                with self.assertRaises(ValueError):
                    await retrieval.get_policy_section("c_" + "a" * 20, scope)
            embed.assert_not_awaited()
            connect.assert_not_awaited()

    def test_vacation_calculator_has_no_legacy_policy_gates(self):
        for employee in ("E004", "E006", "E007"):
            result = tools.check_pto_balance(employee, "2026-12-21", "2026-12-23")
            self.assertFalse({"ninety_day_wait_complete", "blackout_dates", "eligible_employment_type",
                              "policy_reference", "required_business_days_notice"} & result.keys())
            self.assertIn("service_days_at_start", result)

    def test_ingestion_rejects_a_missing_or_unsupported_document_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "policy.md"
            for metadata in ("", "Jurisdiction: TX"):
                path.write_text("# Test\nDocument ID: POL-TEST\n" + metadata + "\n## Rule\nEvidence")
                with self.assertRaisesRegex(ValueError, "jurisdiction"):
                    ingest.prepare(path, Path(directory))

    def test_failed_publication_cannot_delete_removed_documents(self):
        doc = {"document_id": "POL-DRUIM-TEST", "version_id": "new", "title": "Test", "chunks": [{"content": "Rule"}]}
        with patch("sys.argv", ["ingest"]), patch.object(ingest, "prepare", return_value=doc), \
                patch.object(ingest, "current_version", return_value=None), \
                patch.object(ingest, "embed_documents", return_value=[[1.0]]), \
                patch.object(ingest, "publish", side_effect=RuntimeError("publication failed")), \
                patch.object(ingest.psycopg, "connect") as connect, \
                tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "test.md").write_text("placeholder")
            with patch.object(ingest, "corpus_directory", return_value=Path(directory)), self.assertRaises(RuntimeError):
                ingest.main()
            connect.assert_not_called()
