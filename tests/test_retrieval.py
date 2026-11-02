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
        self.assertEqual(len(documents), 16)
        self.assertEqual(len({item["document_id"] for item in documents}), 16)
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

    def test_pdf_sections_continue_across_physical_pages(self):
        directory = corpus_directory()
        cases = (
            ("anti-harassment-policy.pdf", "4. Retaliation", 2,
             "Northwind strictly prohibits retaliation"),
            ("code-of-conduct.pdf", "4. Conflicts of Interest", 2,
             "Romantic or close family relationship"),
            ("code-of-conduct.pdf", "9. Fair Competition", 3,
             "Northwind competes vigorously but fairly"),
        )
        for filename, heading, page, fragment in cases:
            with self.subTest(filename=filename, heading=heading):
                document = prepare(directory / "pdf" / filename, directory)
                matching = [chunk for chunk in document["chunks"]
                            if chunk["section"] == heading and chunk["page_start"] == page]
                self.assertIn(fragment, "\n".join(chunk["content"] for chunk in matching))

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
            connection.execute("DELETE FROM app.policy_versions WHERE document_id=%s", (self.document_id,))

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


if __name__ == "__main__":
    unittest.main()
