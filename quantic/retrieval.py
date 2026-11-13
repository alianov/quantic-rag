"""Exact cosine retrieval, shared by every policy access path."""
import hashlib
import re
from urllib.parse import quote

import psycopg
from psycopg.rows import dict_row

from quantic.config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, corpus_directory, database_parameters
from quantic.embeddings import embed_query, literal

FIELDS = """c.chunk_id AS id,v.document_id,v.title,v.source_path,v.content_hash,v.jurisdiction,c.section,
c.page_start,c.page_end,c.content AS text"""


def evidence(row):
    item = dict(row)
    item["snippet"] = item["text"][:500]
    item["citation"] = f"[{item['id']}]"
    item["url"] = "/api/policies/" + quote(item["document_id"], safe="")
    if item["page_start"]:
        item["url"] += "#page=" + str(item["page_start"])
    item.pop("content_hash", None)
    return item


def validate_jurisdiction(jurisdiction):
    if jurisdiction not in ("US", "CA", "NY"):
        raise ValueError("Choose US, CA or NY policy scope")


async def search_policy_documents(query: str, k: int = 5, jurisdiction: str = "US"):
    validate_jurisdiction(jurisdiction)
    if not isinstance(query, str) or not 1 <= len(query.strip()) <= 2000 or type(k) is not int or not 1 <= k <= 8:
        raise ValueError("Provide a query of 1–2000 characters and k between 1 and 8")
    embedding = literal(await embed_query(query))
    async with await psycopg.AsyncConnection.connect(**database_parameters(), row_factory=dict_row) as connection:
        cursor = await connection.execute(f"""
SELECT {FIELDS}, c.embedding OPERATOR(public.<=>) %s::public.vector AS distance
FROM app.policy_chunks c JOIN app.policy_versions v USING(version_id)
WHERE v.active AND v.embedding_model=%s AND v.embedding_dimensions=%s
AND v.jurisdiction IN ('US', %s)
ORDER BY distance,c.chunk_id LIMIT %s
""", (embedding, EMBEDDING_MODEL, EMBEDDING_DIMENSIONS, jurisdiction, k))
        return {"sources": [evidence(row) for row in await cursor.fetchall()]}


async def get_policy_section(source_id: str, jurisdiction: str = "US"):
    validate_jurisdiction(jurisdiction)
    if not isinstance(source_id, str) or not re.fullmatch(r"c_[a-f0-9]{20}", source_id):
        raise ValueError("A source ID returned by policy search is required")
    async with await psycopg.AsyncConnection.connect(**database_parameters(), row_factory=dict_row) as connection:
        cursor = await connection.execute(f"""
SELECT {FIELDS} FROM app.policy_chunks a
JOIN app.policy_chunks c ON c.version_id=a.version_id AND c.section=a.section
JOIN app.policy_versions v ON v.version_id=c.version_id
WHERE v.active AND a.chunk_id=%s AND v.jurisdiction IN ('US', %s)
ORDER BY c.ordinal
""", (source_id, jurisdiction))
        rows = await cursor.fetchall()
        if not rows:
            return {"error": "section_not_found", "message": "Search current policies and pass a returned source ID."}
        return {"sources": [evidence(row) for row in rows]}


async def sources_current(ids):
    async with await psycopg.AsyncConnection.connect(**database_parameters()) as connection:
        cursor = await connection.execute("""
SELECT c.chunk_id FROM app.policy_chunks c JOIN app.policy_versions v USING(version_id)
WHERE v.active AND c.chunk_id=ANY(%s)
""", (list(ids),))
        return {row[0] for row in await cursor.fetchall()} == set(ids)


async def policy_path(document_id):
    async with await psycopg.AsyncConnection.connect(**database_parameters()) as connection:
        cursor = await connection.execute(
            "SELECT source_path,content_hash FROM app.policy_versions WHERE active AND document_id=%s", (document_id,),
        )
        row = await cursor.fetchone()
    if not row:
        raise FileNotFoundError("No active policy")
    directory = corpus_directory()
    path = (directory / row[0]).resolve()
    if not path.is_relative_to(directory) or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != row[1]:
        raise FileNotFoundError("The active policy source is unavailable")
    return path
