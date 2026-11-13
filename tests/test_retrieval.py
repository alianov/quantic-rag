import hashlib
import math
import os
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from quantic.config import corpus_directory, database_parameters
from quantic.embeddings import vector
from quantic.ingest import chunks, prepare, publish


class IngestionTests(unittest.TestCase):
    def test_real_corpus_formats_ids_and_physical_pdf_pages(self):
        directory = corpus_directory()
        paths = [p for p in directory.rglob("*") if p.suffix.lower() in {".md", ".txt", ".html", ".pdf"}]
        documents = [prepare(path, directory) for path in paths]
        self.assertEqual(len(documents), 15)
        self.assertEqual(len({item["document_id"] for item in documents}), 15)
        self.assertEqual({path.suffix for path in paths}, {".md", ".html", ".txt", ".pdf"})
        for path, document in zip(paths, documents):
            self.assertTrue(document["chunks"])
            for chunk in document["chunks"]:
                self.assertTrue(chunk["section"])
                if path.suffix == ".pdf":
                    self.assertGreaterEqual(chunk["page_start"], 1)
                    self.assertEqual(chunk["page_start"], chunk["page_end"])
                else:
                    self.assertIsNone(chunk["page_start"])

    def test_vectors_reject_bad_values_and_normalize(self):
        self.assertAlmostEqual(sum(value * value for value in vector([1.0] * 768)), 1.0)
        mixed = vector([-3.0, 4.0] + [0.0] * 766)
        self.assertEqual(mixed, [-0.6, 0.8] + [0.0] * 766)
        for values in ([0.0] * 768, [1.0] * 767, [math.nan] * 768, [True] * 768):
            with self.assertRaises(ValueError):
                vector(values)

    def test_pdf_sections_keep_page_and_heading_identity(self):
        directory = corpus_directory()
        cases = (("conduct.pdf", "3. Review and protection", "complete confidentiality cannot be promised"),
                 ("privacy.pdf", "4. Data boundaries", "selected fictional employee"))
        for filename, heading, fragment in cases:
            document = prepare(directory / "core" / filename, directory)
            matching = [chunk for chunk in document["chunks"] if chunk["section"] == heading]
            self.assertIn(fragment, "\n".join(chunk["content"] for chunk in matching))
            self.assertTrue(all(chunk["page_start"] == 1 for chunk in matching))

    def test_chunks_cover_end_and_overlap(self):
        text = " ".join(f"word{i}" for i in range(600))
        parts = list(chunks(text))
        self.assertIn("word599", parts[-1])
        self.assertTrue(any(word in parts[1] for word in parts[0].split()[-10:]))

    def test_vectors_normalize_extreme_finite_magnitudes(self):
        for magnitude in (1e308, 1e-308):
            with self.subTest(magnitude=magnitude):
                result = vector([magnitude] * 768)
                self.assertTrue(all(math.isfinite(value) and value > 0 for value in result))
                self.assertAlmostEqual(sum(value * value for value in result), 1.0)


class SectionLookupTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_mcp_section_schema_uses_only_source_identity(self):
        from quantic import agent
        async with agent.mcp_tools() as tools:
            schema = tools["get_policy_section"].args_schema
            self.assertEqual(set(schema["properties"]), {"source_id", "jurisdiction"})
            self.assertEqual(schema["required"], ["source_id"])
            self.assertEqual(schema["properties"]["source_id"]["type"], "string")

    async def test_invalid_source_ids_fail_before_database_access(self):
        from quantic import retrieval
        with patch.object(retrieval.psycopg.AsyncConnection, "connect", AsyncMock()) as connect:
            for value in (None, 1, "", "POL-DRUIM-PTO", "9. Blackout Periods",
                          "c_" + "a" * 19, "c_" + "A" * 20,
                          "c_" + "a" * 20 + "\n"):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    await retrieval.get_policy_section(value)
            connect.assert_not_awaited()


@unittest.skipUnless(os.environ.get("QUANTIC_TEST_DATABASE") == "1", "Needs disposable provisioned PostgreSQL")
class DatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.document_id = "TEST-" + uuid4().hex

    def document(self, suffix="first", content="Evidence text"):
        version = hashlib.sha256((self.document_id + suffix).encode()).hexdigest()
        return dict(version_id=version, document_id=self.document_id, title="Test policy", source_path="test.txt", content_hash=version,
                    chunks=[dict(chunk_id="c_" + version[:20], ordinal=0, section="Test", page_start=None, page_end=None, content=content)])

    async def asyncTearDown(self):
        import psycopg
        with psycopg.connect(**database_parameters()) as connection:
            connection.execute("DELETE FROM app.policy_versions WHERE document_id=ANY(%s)",
                               ([self.document_id, self.document_id + "-OTHER"],))

    async def test_publication_is_idempotent_and_failed_replacement_preserves_prior(self):
        import psycopg
        from quantic.ingest import current_version
        first = self.document()
        embedding = [[1.0] + [0.0] * 767]
        self.assertTrue(publish(first, embedding))
        self.assertFalse(publish(first, embedding))
        with self.assertRaises(psycopg.errors.CheckViolation):
            publish(self.document("bad", ""), embedding)
        self.assertEqual(current_version(self.document_id), first["version_id"])

    async def test_exact_retrieval_and_stale_citation_rejection(self):
        from quantic import retrieval
        first = self.document()
        embedding = [1.0] + [0.0] * 767
        publish(first, [embedding])
        with patch.object(retrieval, "embed_query", AsyncMock(return_value=embedding)):
            result = await retrieval.search_policy_documents("Evidence text", 8)
        self.assertIn(first["chunks"][0]["chunk_id"], {item["id"] for item in result["sources"]})
        self.assertTrue(await retrieval.sources_current([first["chunks"][0]["chunk_id"]]))
        second = self.document("replacement")
        publish(second, [embedding])
        self.assertFalse(await retrieval.sources_current([first["chunks"][0]["chunk_id"]]))

    async def test_state_search_and_section_reads_never_cross_jurisdiction(self):
        from quantic import retrieval
        ca, ny = self.document("ca"), self.document("ny")
        ny["document_id"] += "-OTHER"
        ca["jurisdiction"], ny["jurisdiction"] = "CA", "NY"
        embedding = [1.0] + [0.0] * 767
        publish(ca, [embedding])
        publish(ny, [embedding])
        ca_id, ny_id = ca["chunks"][0]["chunk_id"], ny["chunks"][0]["chunk_id"]
        with patch.object(retrieval, "embed_query", AsyncMock(return_value=embedding)):
            ca_result = await retrieval.search_policy_documents("leave", 8, "CA")
            ny_result = await retrieval.search_policy_documents("leave", 8, "NY")
            core_result = await retrieval.search_policy_documents("leave", 8, "US")
        self.assertIn(ca_id, {s["id"] for s in ca_result["sources"]})
        self.assertNotIn(ny_id, {s["id"] for s in ca_result["sources"]})
        self.assertIn(ny_id, {s["id"] for s in ny_result["sources"]})
        self.assertNotIn(ca_id, {s["id"] for s in ny_result["sources"]})
        self.assertFalse({ca_id, ny_id} & {s["id"] for s in core_result["sources"]})
        self.assertEqual((await retrieval.get_policy_section(ny_id, "CA"))["error"], "section_not_found")
        self.assertEqual((await retrieval.get_policy_section(ny_id, "NY"))["sources"][0]["id"], ny_id)

    async def test_section_expands_source_identity_without_crossing_version_or_heading(self):
        from quantic import retrieval
        from quantic.agent import mcp_tools, tool_result
        document = self.document()
        document["chunks"] = [
            dict(chunk_id="c_" + hashlib.sha256((self.document_id + str(ordinal)).encode()).hexdigest()[:20],
                 ordinal=ordinal, section=heading, page_start=None, page_end=None, content=text)
            for ordinal, heading, text in (
                (2, "9. Blackout Periods", "Continued blackout conditions."),
                (1, "6. Sick Leave", "Unrelated sick leave."),
                (0, "9. Blackout Periods", "Initial blackout conditions."),
            )
        ]
        embedding = [1.0] + [0.0] * 767
        publish(document, [embedding] * 3)
        other = self.document("other-document", "Unrelated document with the same heading.")
        other["document_id"] += "-OTHER"
        other["chunks"][0]["section"] = "9. Blackout Periods"
        publish(other, [embedding])

        anchor = document["chunks"][0]["chunk_id"]
        result = await retrieval.get_policy_section(anchor)
        expected = [document["chunks"][2], document["chunks"][0]]
        self.assertEqual([source["id"] for source in result["sources"]],
                         [chunk["chunk_id"] for chunk in expected])
        self.assertEqual([source["text"] for source in result["sources"]],
                         [chunk["content"] for chunk in expected])
        self.assertEqual({source["document_id"] for source in result["sources"]}, {self.document_id})
        self.assertEqual({source["section"] for source in result["sources"]}, {"9. Blackout Periods"})
        async with mcp_tools() as tools:
            through_mcp = tool_result(await tools["get_policy_section"].ainvoke({"source_id": anchor}))
        self.assertEqual(through_mcp, result)

        missing = "c_" + hashlib.sha256((self.document_id + "missing").encode()).hexdigest()[:20]
        self.assertEqual((await retrieval.get_policy_section(missing))["error"], "section_not_found")
        replacement = self.document("replacement", "Replacement current section.")
        publish(replacement, [embedding])
        self.assertEqual((await retrieval.get_policy_section(anchor))["error"], "section_not_found")
        current = await retrieval.get_policy_section(replacement["chunks"][0]["chunk_id"])
        self.assertEqual([source["id"] for source in current["sources"]],
                         [replacement["chunks"][0]["chunk_id"]])
        async with mcp_tools() as tools:
            stale = tool_result(await tools["get_policy_section"].ainvoke({"source_id": anchor}))
            self.assertEqual(stale["error"], "section_not_found")


if __name__ == "__main__":
    unittest.main()
