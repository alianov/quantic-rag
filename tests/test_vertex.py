import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import os
from pathlib import Path
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from google.auth.credentials import AnonymousCredentials
from google.auth.exceptions import DefaultCredentialsError
from langchain_core.messages import HumanMessage

from quantic import agent, config, embeddings

PROJECT = "quantic-test-api"
ENVIRONMENT = {
    "GOOGLE_CLOUD_PROJECT": PROJECT,
    "GOOGLE_API_KEY": "unused-google-key",
    "GEMINI_API_KEY": "unused-gemini-key",
    "GOOGLE_GENAI_USE_VERTEXAI": "false",
}


def embedded(values):
    return SimpleNamespace(embeddings=[SimpleNamespace(values=values)])


class VertexSettingsTests(unittest.TestCase):
    def test_local_clients_use_explicit_key_without_adc_or_vertex(self):
        environment = {**ENVIRONMENT, "APP_ENV": "local", "GEMINI_API_KEY": "local-test-key",
                       "GOOGLE_GENAI_USE_VERTEXAI": "true"}
        with patch.dict(os.environ, environment, clear=True), patch.object(config.google.auth, "default") as discover:
            embedding_client = embeddings.client()
            chat = agent.model_client()
            try:
                for client in (embedding_client, chat.client):
                    self.assertFalse(client._api_client.vertexai)
                    self.assertEqual(client._api_client.api_key, "local-test-key")
                discover.assert_not_called()
            finally:
                embedding_client.close()
                chat.client.close()
        for missing in ("", " "):
            with patch.dict(os.environ, {**environment, "GEMINI_API_KEY": missing}, clear=True), \
                    patch.object(config.google.auth, "default") as discover:
                with self.assertRaisesRegex(RuntimeError, "GEMINI_API_KEY"):
                    config.model_parameters("global")
                discover.assert_not_called()

    def test_database_passwords_use_env_only_locally_and_files_in_production(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "password"
            path.write_text("file-test-password\n")
            environment = {"DATABASE_PASSWORD": "local-runtime", "DATABASE_MIGRATOR_PASSWORD": "local-migrator",
                           "DATABASE_PASSWORD_FILE": str(path), "DATABASE_MIGRATOR_PASSWORD_FILE": str(path)}
            with patch.dict(os.environ, {**environment, "APP_ENV": "local"}, clear=True):
                self.assertEqual(config.database_parameters()["password"], "local-runtime")
                self.assertEqual(config.database_parameters(migrator=True)["password"], "local-migrator")
                for invalid in ("", " ", "two\nlines", "two\rlines"):
                    with patch.dict(os.environ, {"DATABASE_PASSWORD": invalid}):
                        with self.assertRaisesRegex(RuntimeError, "DATABASE_PASSWORD"):
                            config.database_parameters()
            with patch.dict(os.environ, {**environment, "APP_ENV": "production"}, clear=True):
                self.assertEqual(config.database_parameters()["password"], "file-test-password")
                self.assertEqual(config.database_parameters(migrator=True)["password"], "file-test-password")
                del os.environ["DATABASE_PASSWORD_FILE"]
                with self.assertRaisesRegex(RuntimeError, "DATABASE_PASSWORD_FILE"):
                    config.database_parameters()

    def test_project_required_before_credential_discovery(self):
        for environment in ({}, {"GOOGLE_CLOUD_PROJECT": " "}):
            with self.subTest(environment=environment), patch.dict(os.environ, environment, clear=True), \
                    patch.object(config.google.auth, "default") as discover:
                with self.assertRaisesRegex(RuntimeError, "GOOGLE_CLOUD_PROJECT"):
                    config.model_parameters("global")
                discover.assert_not_called()

    def test_both_clients_use_explicit_adc_project_quota_and_locations(self):
        credentials = AnonymousCredentials()
        with patch.dict(os.environ, ENVIRONMENT, clear=True), \
                patch.object(config.google.auth, "default", return_value=(credentials, "ignored-project")) as discover, \
                patch.object(embeddings.genai, "Client") as embedding_client, \
                patch.object(agent, "ChatGoogleGenerativeAI") as chat_client:
            embeddings.client()
            agent.model_client()
        self.assertEqual(discover.call_count, 2)
        for call in discover.call_args_list:
            self.assertEqual(call.kwargs, {
                "scopes": ["https://www.googleapis.com/auth/cloud-platform"],
                "quota_project_id": PROJECT,
            })
        for factory, location in ((embedding_client, "us-central1"), (chat_client, "global")):
            parameters = factory.call_args.kwargs
            self.assertIs(parameters["credentials"], credentials)
            self.assertIs(parameters["vertexai"], True)
            self.assertEqual(parameters["project"], PROJECT)
            self.assertEqual(parameters["location"], location)
            self.assertIsNone(parameters.get("api_key"))
        self.assertEqual(chat_client.call_args.kwargs["model"], "gemini-3.8-flash")
        self.assertEqual(chat_client.call_args.kwargs["retries"], 2)
        self.assertEqual(chat_client.call_args.kwargs["request_timeout"], 45)

    def test_missing_adc_never_falls_back_to_ambient_api_keys(self):
        with patch.dict(os.environ, ENVIRONMENT, clear=True), \
                patch.object(config.google.auth, "default", side_effect=DefaultCredentialsError("No ADC")), \
                patch.object(embeddings.genai, "Client") as embedding_client, \
                patch.object(agent, "ChatGoogleGenerativeAI") as chat_client:
            for factory in (embeddings.client, agent.model_client):
                with self.assertRaises(DefaultCredentialsError):
                    factory()
            embedding_client.assert_not_called()
            chat_client.assert_not_called()

    def test_installed_sdks_keep_vertex_adc_even_with_ambient_api_keys(self):
        with patch.dict(os.environ, ENVIRONMENT, clear=True), \
                patch.object(config.google.auth, "default", return_value=(AnonymousCredentials(), None)):
            embedding_client = embeddings.client()
            chat = agent.model_client()
            try:
                for client in (embedding_client, chat.client):
                    self.assertTrue(client._api_client.vertexai)
                    self.assertEqual(client._api_client.project, PROJECT)
                    self.assertIsNone(client._api_client.api_key)
                request = chat._prepare_request([HumanMessage(content="Offline retry configuration check")])
                self.assertEqual(request["config"].http_options.retry_options.attempts, 2)
                self.assertEqual(request["config"].http_options.timeout, 45000)
                self.assertEqual(request["config"].thinking_config.thinking_level.value, "LOW")
            finally:
                embedding_client.close()
                chat.client.close()

    def test_native_checker_schema_keeps_tools_off_and_original_generation_unchanged(self):
        with patch.dict(os.environ, ENVIRONMENT, clear=True), \
                patch.object(config.google.auth, "default", return_value=(AnonymousCredentials(), None)):
            chat = agent.model_client()
            try:
                messages = [HumanMessage(content="Offline schema configuration check")]
                generation = chat.bind_tools([{
                    "name": "offline_tool", "description": "Offline binding check",
                    "parameters": {"type": "object", "properties": {}},
                }])
                before = chat._prepare_request(messages, **generation.kwargs)["config"].model_dump()
                checker = chat.bind(response_mime_type="application/json", response_json_schema=agent.CHECK_SCHEMA)
                native = chat._prepare_request(messages, **checker.kwargs)["config"]
                self.assertIs(checker.bound, chat)
                self.assertEqual(native.response_mime_type, "application/json")
                self.assertEqual(native.response_json_schema, agent.CHECK_SCHEMA)
                self.assertIn("request_claims", native.response_json_schema["required"])
                self.assertEqual(native.response_json_schema["properties"]["request_claims"],
                                 {"type": "array", "items": {"type": "string"}})
                self.assertIn("evidence_gaps", native.response_json_schema["required"])
                self.assertEqual(native.response_json_schema["properties"]["evidence_gaps"],
                                 {"type": "array", "items": {"type": "string"}})
                source_ids = native.response_json_schema["properties"]["policy_claims"]["items"]["properties"]["source_ids"]
                self.assertEqual(source_ids, {"type": "array", "items": {"type": "string"},
                                              "minItems": 1, "maxItems": 1})
                self.assertIsNone(native.tools)
                self.assertIsNone(native.tool_config)
                self.assertEqual(native.http_options.retry_options.attempts, 2)
                self.assertEqual(native.http_options.timeout, 45000)
                self.assertTrue(before["tools"])
                self.assertIsNone(before["response_json_schema"])
                self.assertIsNone(before["response_mime_type"])
                self.assertEqual(chat._prepare_request(messages, **generation.kwargs)["config"].model_dump(), before)
            finally:
                chat.client.close()


class VertexEmbeddingTests(unittest.IsolatedAsyncioTestCase):
    async def test_native_selected_employee_tools_keep_other_arguments_and_public_schemas(self):
        async with agent.mcp_tools() as tools:
            schemas = {name: deepcopy(tool.args_schema) for name, tool in tools.items()}
            with patch.dict(os.environ, ENVIRONMENT, clear=True), \
                    patch.object(config.google.auth, "default", return_value=(AnonymousCredentials(), None)):
                chat = agent.model_client()
                try:
                    messages = [HumanMessage(content="Offline selected employee binding check")]
                    original = chat.bind_tools(list(tools.values()))
                    baseline = chat._prepare_request(messages, **original.kwargs)["config"]
                    selected = agent.model_tools(tools, "E003")
                    self.assertEqual({item["name"] for item in selected}, agent.TOOL_NAMES)
                    for item in selected:
                        expected = deepcopy(schemas[item["name"]])
                        if item["name"] in agent.EMPLOYEE_TOOLS:
                            del expected["properties"]["employee_id"]
                            expected["required"].remove("employee_id")
                        if item["name"] in agent.POLICY_TOOLS:
                            del expected["properties"]["jurisdiction"]
                        self.assertEqual(item["parameters"], expected)
                        self.assertEqual(item["description"], tools[item["name"]].description)
                    bound = chat.bind_tools(selected)
                    native = chat._prepare_request(messages, **bound.kwargs)["config"]
                    declarations = {item.name: item for tool in native.tools for item in tool.function_declarations}
                    prior = {item.name: item for tool in baseline.tools for item in tool.function_declarations}
                    self.assertEqual(set(declarations), agent.TOOL_NAMES)
                    self.assertIsNone(declarations["lookup_employee_profile"].parameters)
                    for name, fields in (("check_pto_balance", {"start_date", "end_date"}),
                                         ("draft_hr_email", {"subject", "body"})):
                        self.assertEqual(set(declarations[name].parameters.properties), fields)
                        self.assertEqual(set(declarations[name].parameters.required), fields)
                    for name in agent.POLICY_TOOLS:
                        expected = prior[name].model_copy(deep=True)
                        del expected.parameters.properties["jurisdiction"]
                        self.assertEqual(declarations[name].model_dump(), expected.model_dump())
                    unselected = chat.bind_tools(agent.model_tools(tools, None))
                    self.assertEqual(chat._prepare_request(messages, **unselected.kwargs)["config"].tools, baseline.tools)
                    checker = chat.bind(response_mime_type="application/json", response_json_schema=agent.CHECK_SCHEMA)
                    self.assertIsNone(chat._prepare_request(messages, **checker.kwargs)["config"].tools)
                    self.assertEqual({name: tool.args_schema for name, tool in tools.items()}, schemas)
                    for name in agent.EMPLOYEE_TOOLS:
                        self.assertIn("employee_id", tools[name].args_schema["required"])
                finally:
                    chat.client.close()

    def test_document_requests_are_single_text_in_order_on_one_client(self):
        opened = MagicMock()
        api = opened.__enter__.return_value
        api.models.embed_content.side_effect = [
            embedded([3.0, 4.0] + [0.0] * 766),
            embedded([-4.0, 3.0] + [0.0] * 766),
        ]
        with patch.object(embeddings, "client", return_value=opened) as factory:
            result = embeddings.embed_documents(["First text", "Second text"], "PTO policy")
        factory.assert_called_once_with()
        self.assertEqual(result, [[0.6, 0.8] + [0.0] * 766, [-0.8, 0.6] + [0.0] * 766])
        requests = api.models.embed_content.call_args_list
        self.assertEqual([call.kwargs["contents"] for call in requests], ["First text", "Second text"])
        for call in requests:
            self.assertEqual(call.kwargs["model"], "gemini-embedding-001")
            settings = call.kwargs["config"]
            self.assertEqual(settings.task_type, "RETRIEVAL_DOCUMENT")
            self.assertEqual(settings.title, "PTO policy")
            self.assertEqual(settings.output_dimensionality, 768)

    def test_document_count_and_dimensions_fail_before_next_request(self):
        bad_responses = [
            SimpleNamespace(embeddings=None),
            SimpleNamespace(embeddings=[]),
            SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0] * 768)] * 2),
            embedded([1.0] * 767),
        ]
        for bad in bad_responses:
            with self.subTest(response=bad), patch.object(embeddings, "client") as factory:
                api = factory.return_value.__enter__.return_value
                api.models.embed_content.return_value = bad
                with self.assertRaises((RuntimeError, ValueError)):
                    embeddings.embed_documents(["First", "Never requested"], "PTO")
                self.assertEqual(api.models.embed_content.call_count, 1)

    async def test_query_uses_query_task_type_and_validates_single_result(self):
        opened = MagicMock()
        api = opened.aio.__aenter__.return_value
        api.models.embed_content = AsyncMock(return_value=embedded([1.0] + [0.0] * 767))
        with patch.object(embeddings, "client", return_value=opened):
            self.assertEqual(await embeddings.embed_query("PTO?"), [1.0] + [0.0] * 767)
            request = api.models.embed_content.call_args.kwargs
            self.assertEqual(request["contents"], "PTO?")
            self.assertEqual(request["config"].task_type, "RETRIEVAL_QUERY")
            self.assertEqual(request["config"].output_dimensionality, 768)
            api.models.embed_content.return_value = SimpleNamespace(embeddings=[])
            with self.assertRaises(RuntimeError):
                await embeddings.embed_query("PTO?")
            api.models.embed_content.return_value = SimpleNamespace(
                embeddings=[SimpleNamespace(values=[1.0] * 768)] * 2,
            )
            with self.assertRaises(RuntimeError):
                await embeddings.embed_query("PTO?")
            api.models.embed_content.return_value = embedded([1.0] * 767)
            with self.assertRaises(ValueError):
                await embeddings.embed_query("PTO?")

    async def test_query_deadline_cancels_blocked_factory_before_rpc(self):
        loop = asyncio.get_running_loop()
        deadline = asyncio.timeout(None)
        release, finished = Event(), Event()
        opened = MagicMock()

        async def pending_rpc(*args, **kwargs):
            await asyncio.Future()

        rpc = opened.aio.__aenter__.return_value.models.embed_content = AsyncMock(side_effect=pending_rpc)

        def blocked_factory():
            # Start the short deadline only once the factory really enters.
            loop.call_soon_threadsafe(deadline.reschedule, loop.time() + 0.01)
            try:
                # Watchdog lets this regression test terminate on blocking code.
                release.wait(1)
                return opened
            finally:
                finished.set()

        try:
            with patch.object(embeddings, "client", side_effect=blocked_factory):
                with self.assertRaises(TimeoutError):
                    async with deadline:
                        await embeddings.embed_query("PTO?")
                rpc.assert_not_awaited()
        finally:
            release.set()
            self.assertTrue(await asyncio.to_thread(finished.wait, 5))

    async def test_answer_deadline_cancels_blocked_factory_before_rpc(self):
        loop = asyncio.get_running_loop()
        deadline = asyncio.timeout(None)
        release, finished = Event(), Event()
        model = MagicMock()
        model.bind_tools.return_value = model

        async def pending_rpc(*args, **kwargs):
            await asyncio.Future()

        model.ainvoke = AsyncMock(side_effect=pending_rpc)

        @asynccontextmanager
        async def opened_tools():
            yield {name: MagicMock() for name in agent.TOOL_NAMES}

        def blocked_factory():
            loop.call_soon_threadsafe(deadline.reschedule, loop.time() + 0.01)
            try:
                release.wait(1)
                return model
            finally:
                finished.set()

        try:
            with patch.object(agent, "reserve_message", AsyncMock(return_value=True)), \
                    patch.object(agent, "mcp_tools", opened_tools), \
                    patch.object(agent, "model_client", side_effect=blocked_factory), \
                    patch.object(agent.asyncio, "timeout", return_value=deadline):
                result = await agent.answer("Can I take PTO?", "E003")
            self.assertEqual(result["status"], "timeout")
            model.bind_tools.assert_not_called()
            model.ainvoke.assert_not_awaited()
        finally:
            release.set()
            self.assertTrue(await asyncio.to_thread(finished.wait, 5))

    async def test_mcp_child_receives_adc_settings_without_api_keys(self):
        client = MagicMock()
        session = client.session.return_value.__aenter__.return_value
        environment = {**ENVIRONMENT, "GOOGLE_APPLICATION_CREDENTIALS": "/local/adc.json",
                       "GEMINI_API_KEY_FILE": "/unused/key", "DATABASE_MIGRATOR_PASSWORD_FILE": "/unused/migrator"}
        shared = {"DATABASE_HOST": "custom-db", "DATABASE_PORT": "5437", "DATABASE_NAME": "quantic-test",
                  "DATABASE_PASSWORD_FILE": "/local/runtime", "CORPUS_DIR": "/local/policies",
                  "MOCK_DATA_DIR": "/local/fixtures", "DEMO_AS_OF": "2026-11-01",
                  "PATH": "/usr/local/bin:/usr/bin", "PYTHONPATH": "/app"}
        environment.update(shared)
        with patch.dict(os.environ, environment, clear=True), \
                patch.object(agent, "MultiServerMCPClient", return_value=client) as factory, \
                patch.object(agent, "load_mcp_tools", AsyncMock(
                    return_value=[SimpleNamespace(name=name) for name in agent.TOOL_NAMES])) as load:
            async with agent.mcp_tools():
                pass
        load.assert_awaited_once_with(session, handle_tool_errors=False)
        child_environment = factory.call_args.args[0]["hr"]["env"]
        self.assertEqual(child_environment["GOOGLE_CLOUD_PROJECT"], PROJECT)
        self.assertEqual(child_environment["GOOGLE_APPLICATION_CREDENTIALS"], "/local/adc.json")
        for name, value in shared.items():
            self.assertEqual(child_environment[name], value)
        self.assertFalse({"GOOGLE_API_KEY", "GEMINI_API_KEY", "GEMINI_API_KEY_FILE",
                          "DATABASE_MIGRATOR_PASSWORD_FILE"} & child_environment.keys())

    async def test_local_mcp_receives_key_and_runtime_password_without_admin_passwords(self):
        client = MagicMock()
        environment = {"APP_ENV": "local", "GEMINI_API_KEY": "local-test-key",
                       "DATABASE_PASSWORD": "local-runtime", "DATABASE_MIGRATOR_PASSWORD": "unused-migrator",
                       "POSTGRES_BOOTSTRAP_PASSWORD": "unused-bootstrap"}
        with patch.dict(os.environ, environment, clear=True), \
                patch.object(agent, "MultiServerMCPClient", return_value=client) as factory, \
                patch.object(agent, "load_mcp_tools", AsyncMock(
                    return_value=[SimpleNamespace(name=name) for name in agent.TOOL_NAMES])):
            async with agent.mcp_tools():
                pass
        self.assertEqual(factory.call_args.args[0]["hr"]["env"], {
            "APP_ENV": "local", "GEMINI_API_KEY": "local-test-key", "DATABASE_PASSWORD": "local-runtime",
            "PYTHONUNBUFFERED": "1"})


if __name__ == "__main__":
    unittest.main()
