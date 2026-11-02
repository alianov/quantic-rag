"""Global AI allowance: gate before AI, plus atomic SQL on test-owned tables."""
import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from langchain_core.messages import AIMessage
import psycopg

from quantic import agent, usage
from quantic.config import database_parameters


class UsageGateTests(unittest.IsolatedAsyncioTestCase):
    async def test_exhausted_with_prior_history_never_opens_mcp_or_model(self):
        with patch.object(agent, "reserve_message", AsyncMock(return_value=False)) as reserve, \
                patch.object(agent, "mcp_tools") as mcp, patch.object(agent, "model_client") as model:
            result = await agent.answer("Follow up on PTO", "E003", [{"role": "assistant", "content": "Prior answer"}])
        self.assertEqual(result["status"], "limit")
        self.assertIn("50 AI messages", result["answer"])
        self.assertIn("midnight in Los Angeles", result["answer"])
        self.assertEqual(result["trace"], [{"type": "quota", "status": "exhausted", "daily_limit": 50,
                                           "timezone": "America/Los_Angeles"}])
        reserve.assert_awaited_once_with()
        mcp.assert_not_called()
        model.assert_not_called()

    async def test_database_failure_fails_closed_and_invalid_input_uses_no_allowance(self):
        with patch.object(agent, "reserve_message", AsyncMock(side_effect=RuntimeError("PRIVATE DATABASE DETAIL"))) as reserve, \
                patch.object(agent, "mcp_tools") as mcp, patch.object(agent, "model_client") as model:
            result = await agent.answer("Check policy", None)
            self.assertEqual(result["status"], "unavailable")
            self.assertNotIn("PRIVATE DATABASE DETAIL", json.dumps(result))
            reserve.assert_awaited_once_with()
            mcp.assert_not_called()
            model.assert_not_called()
            reserve.reset_mock()
            for question, employee in (("", "E003"), ("Check policy", "bad employee")):
                result = await agent.answer(question, employee)
                self.assertEqual(result["status"], "clarification")
            reserve.assert_not_awaited()

    async def test_real_path_reserves_once_before_work_and_failed_attempt_is_not_refunded(self):
        events = []

        async def reserve():
            events.append("reserve")
            return True

        @asynccontextmanager
        async def opened():
            events.append("mcp")
            yield {}

        model = MagicMock()
        model.bind_tools.return_value = model
        model.ainvoke = AsyncMock(return_value=AIMessage(content=json.dumps({
            "status": "clarification", "answer": "Which dates?", "citations": []})))

        def client():
            events.append("model")
            return model

        with patch.object(agent, "reserve_message", AsyncMock(side_effect=reserve)) as reserve_mock, \
                patch.object(agent, "mcp_tools", opened), patch.object(agent, "model_client", side_effect=client):
            result = await agent.answer("Can I take PTO?", "E003")
            self.assertEqual(result["status"], "clarification")
            self.assertEqual(events, ["reserve", "mcp", "model"])
            self.assertEqual(result["trace"][0]["status"], "reserved")
            model.ainvoke.side_effect = RuntimeError("provider failed")
            result = await agent.answer("Another request", "E003")
            self.assertEqual(result["status"], "unavailable")
            self.assertEqual(reserve_mock.await_count, 2)

    async def test_injected_model_skips_meter_and_reservation_obeys_overall_timeout(self):
        @asynccontextmanager
        async def opened():
            yield {}

        model = MagicMock()
        model.bind_tools.return_value = model
        model.ainvoke = AsyncMock(return_value=AIMessage(content=json.dumps({
            "status": "clarification", "answer": "Which dates?", "citations": []})))
        with patch.object(agent, "reserve_message", AsyncMock()) as reserve, patch.object(agent, "mcp_tools", opened):
            result = await agent.answer("A test request", None, model=model)
        self.assertEqual(result["status"], "clarification")
        reserve.assert_not_awaited()

        async def stalled():
            await asyncio.Future()

        with patch.object(agent, "reserve_message", stalled), patch.object(agent, "limits", return_value=(8, 0.01)), \
                patch.object(agent, "mcp_tools") as mcp, patch.object(agent, "model_client") as client:
            result = await agent.answer("A real request", None)
        self.assertEqual(result["status"], "timeout")
        mcp.assert_not_called()
        client.assert_not_called()


@unittest.skipUnless(os.environ.get("QUANTIC_TEST_DATABASE") == "1", "Needs disposable provisioned PostgreSQL")
class UsageDatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.table = "app.test_daily_ai_usage_" + uuid4().hex
        migration = Path(__file__).resolve().parents[1] / "migrations/002_daily_ai_usage.sql"
        async with await psycopg.AsyncConnection.connect(**database_parameters(migrator=True)) as connection:
            await connection.execute(migration.read_text().replace("app.daily_ai_usage", self.table))
        self.addAsyncCleanup(self.drop_table)
        patcher = patch.object(usage, "RESERVE_SQL", usage.RESERVE_SQL.replace("app.daily_ai_usage", self.table))
        patcher.start()
        self.addCleanup(patcher.stop)

    async def drop_table(self):
        async with await psycopg.AsyncConnection.connect(**database_parameters(migrator=True)) as connection:
            await connection.execute("DROP TABLE IF EXISTS " + self.table)

    async def test_concurrent_fifty_one_reservations_allow_exactly_fifty_and_persist(self):
        allowed = await asyncio.gather(*(usage.reserve_message() for _ in range(51)))
        self.assertEqual(allowed.count(True), 50)
        self.assertEqual(allowed.count(False), 1)
        # A fresh connection sees committed usage; another request stays denied.
        async with await psycopg.AsyncConnection.connect(**database_parameters()) as connection:
            rows = await (await connection.execute("SELECT messages FROM " + self.table)).fetchall()
        self.assertEqual(rows, [(50,)])
        self.assertFalse(await usage.reserve_message())
        for invalid in (0, 51):
            with self.assertRaises(psycopg.errors.CheckViolation):
                async with await psycopg.AsyncConnection.connect(**database_parameters()) as connection:
                    await connection.execute("UPDATE " + self.table + " SET messages=%s", (invalid,))

    async def test_yesterday_is_separate_and_day_comes_from_los_angeles_database_clock(self):
        parameters = database_parameters()
        async with await psycopg.AsyncConnection.connect(**parameters) as connection:
            # Pick a session timezone whose CURRENT_DATE differs from Los Angeles
            # now, so replacing the explicit zone with CURRENT_DATE fails this test.
            for zone in ("Etc/GMT-14", "Etc/GMT+12"):
                cursor = await connection.execute("SELECT (statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date, (statement_timestamp() AT TIME ZONE %s)::date", (zone,))
                los_angeles, session_day = await cursor.fetchone()
                if los_angeles != session_day:
                    break
            self.assertNotEqual(los_angeles, session_day)
            await connection.execute("INSERT INTO " + self.table + " VALUES (%s::date - 1, 50)", (los_angeles,))
        parameters["options"] += " -c timezone=" + zone
        with patch.object(usage, "database_parameters", return_value=parameters):
            self.assertTrue(await usage.reserve_message())
        async with await psycopg.AsyncConnection.connect(**parameters) as connection:
            rows = await (await connection.execute("SELECT usage_date, messages FROM " + self.table + " ORDER BY usage_date")).fetchall()
        self.assertEqual(rows[-1], (los_angeles, 1))
        self.assertEqual(rows[0][1], 50)
        self.assertEqual((rows[-1][0] - rows[0][0]).days, 1)

    async def test_fixed_midnight_boundaries_in_standard_and_daylight_time(self):
        # Supply fixed DB timestamps while retaining the exact production zone
        # expression, so this check also works when today's UTC and LA agree.
        query = usage.RESERVE_SQL
        for instant in ("2026-11-02 07:59:59+00", "2026-11-02 08:00:00+00",
                        "2026-07-01 06:59:59+00", "2026-07-01 07:00:00+00"):
            with patch.object(usage, "RESERVE_SQL", query.replace("statement_timestamp()", "TIMESTAMPTZ '" + instant + "'")):
                self.assertTrue(await usage.reserve_message())
        async with await psycopg.AsyncConnection.connect(**database_parameters()) as connection:
            rows = await (await connection.execute("SELECT usage_date, messages FROM " + self.table + " ORDER BY usage_date")).fetchall()
        self.assertEqual([(day.isoformat(), count) for day, count in rows], [
            ("2026-06-30", 1), ("2026-07-01", 1), ("2026-11-01", 1), ("2026-11-02", 1)])


if __name__ == "__main__":
    unittest.main()
