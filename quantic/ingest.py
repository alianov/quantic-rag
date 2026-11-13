"""Heading-aware ingestion; publish each complete source version atomically."""
import argparse
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import re

import psycopg
from pypdf import PdfReader

from quantic.config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, corpus_directory, database_parameters
from quantic.embeddings import embed_documents, literal

PROFILE = "druim-handbook-1-headings-1600-overlap160"


class HTMLText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.hidden += 1
        elif not self.hidden:
            if tag in ("h1", "h2", "h3", "h4"):
                self.parts.append("\n" + "#" * int(tag[1]) + " ")
            elif tag in ("p", "div", "tr", "li", "br"):
                self.parts.append("\n")
            elif tag in ("td", "th"):
                self.parts.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head"):
            self.hidden -= 1
        elif not self.hidden and tag in ("p", "div", "tr", "li", "h1", "h2", "h3", "h4"):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def pages(path):
    if path.suffix.lower() == ".pdf":
        return [(index, page.extract_text() or "") for index, page in enumerate(PdfReader(path).pages, 1)]
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".html":
        parser = HTMLText()
        parser.feed(text)
        text = "".join(parser.parts)
    return [(None, text)]


def sections(text, heading="Introduction"):
    body = []
    for line in text.splitlines():
        line = line.strip()
        if re.match(r"^#{1,6}\s+|^\d+(?:\.\d+)*\.\s+", line):
            if any(body):
                yield heading, "\n".join(body).strip()
            heading, body = line.lstrip("# "), []
        else:
            body.append(line)
    yield heading, "\n".join(body).strip()


def chunks(text, size=1600, overlap=160):
    if not 0 <= overlap < size:
        raise ValueError("Invalid chunk overlap")
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            end = max(text.rfind(" ", start + size // 2, end), start + size // 2)
        value = text[start:end].strip()
        if value:
            yield value
        if end == len(text):
            break
        start = max(start + 1, end - overlap)


def prepare(path, directory=None):
    directory = directory or corpus_directory()
    source_pages = pages(path)
    all_text = "\n".join(text for _, text in source_pages)
    match = re.search(r"\bDocument\s+ID\s*:\s*(POL-[A-Z0-9-]+)", all_text.replace("*", ""))
    if not match:
        raise ValueError(f"Source has no document ID: {path.name}")
    document_id = match[1]
    scope = re.search(r"\bJurisdiction\s*:\s*(US|CA|NY)\b", all_text.replace("*", ""))
    if not scope:
        raise ValueError(f"Source has no supported jurisdiction: {path.name}")
    title = next((line.strip().lstrip("# ") for line in all_text.splitlines() if line.strip()), document_id)
    content_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    source_path = path.resolve().relative_to(directory.resolve()).as_posix()
    version_id = hashlib.sha256(
        f"{document_id}:{source_path}:{content_hash}:{EMBEDDING_MODEL}:{EMBEDDING_DIMENSIONS}:{PROFILE}".encode()
    ).hexdigest()
    prepared = []
    heading = "Introduction"
    for page, text in source_pages:
        for heading, body in sections(text, heading):
            for piece in chunks(body):
                ordinal = len(prepared)
                prepared.append(dict(
                    chunk_id="c_" + hashlib.sha256(f"{version_id}:{ordinal}".encode()).hexdigest()[:20],
                    ordinal=ordinal, section=heading, page_start=page, page_end=page,
                    content=heading + "\n" + piece,
                ))
    if not prepared:
        raise ValueError(f"Source has no extractable text: {path.name}")
    return dict(
        version_id=version_id, document_id=document_id, title=title,
        source_path=source_path,
        content_hash=content_hash, jurisdiction=scope[1], chunks=prepared,
    )


def current_version(document_id):
    with psycopg.connect(**database_parameters()) as connection:
        row = connection.execute(
            "SELECT version_id FROM app.policy_versions WHERE document_id=%s AND active", (document_id,),
        ).fetchone()
        return row[0] if row else None


def publish(document, embeddings):
    if len(document["chunks"]) != len(embeddings):
        raise ValueError("Every chunk requires an embedding")
    vectors = [literal(values) for values in embeddings]
    with psycopg.connect(**database_parameters()) as connection:
        connection.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (document["document_id"],))
        current = connection.execute(
            "SELECT version_id FROM app.policy_versions WHERE document_id=%s AND active", (document["document_id"],),
        ).fetchone()
        if current and current[0] == document["version_id"]:
            return False
        connection.execute(
            "UPDATE app.policy_versions SET active=false WHERE document_id=%s AND active", (document["document_id"],),
        )
        connection.execute("DELETE FROM app.policy_chunks WHERE version_id=%s", (document["version_id"],))
        connection.execute("""
INSERT INTO app.policy_versions
 (version_id,document_id,title,source_path,content_hash,embedding_model,embedding_dimensions,jurisdiction,active)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,true)
ON CONFLICT (version_id) DO UPDATE SET active=true
""", (
            document["version_id"], document["document_id"], document["title"], document["source_path"],
            document["content_hash"], EMBEDDING_MODEL, EMBEDDING_DIMENSIONS, document.get("jurisdiction", "US"),
        ))
        with connection.cursor() as cursor:
            cursor.executemany("""
INSERT INTO app.policy_chunks (chunk_id,version_id,ordinal,section,page_start,page_end,content,embedding)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s::public.vector)
""", [(
                chunk["chunk_id"], document["version_id"], chunk["ordinal"], chunk["section"],
                chunk["page_start"], chunk["page_end"], chunk["content"], embedding,
            ) for chunk, embedding in zip(document["chunks"], vectors)])
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Parse sources without credentials or cloud calls")
    args = parser.parse_args()
    directory = corpus_directory()
    paths = sorted(path for path in directory.rglob("*") if path.suffix.lower() in {".md", ".txt", ".html", ".pdf"})
    documents = [prepare(path, directory) for path in paths]
    if not documents or len({item["document_id"] for item in documents}) != len(documents):
        raise ValueError("Corpus must contain unique document IDs")
    for document in documents:
        if args.check:
            print(f"{document['document_id']}: {len(document['chunks'])} chunks")
        elif current_version(document["document_id"]) != document["version_id"]:
            embedded = []
            for start in range(0, len(document["chunks"]), 32):
                embedded.extend(embed_documents(
                    [chunk["content"] for chunk in document["chunks"][start:start + 32]], document["title"],
                ))
            publish(document, embedded)
            print(f"Published {document['document_id']}")
        else:
            print(f"Unchanged {document['document_id']}")
    if not args.check:
        # Retire removed documents only after every replacement was published successfully.
        with psycopg.connect(**database_parameters()) as connection:
            connection.execute("DELETE FROM app.policy_versions WHERE NOT (document_id=ANY(%s))",
                               ([document["document_id"] for document in documents],))


if __name__ == "__main__":
    main()
