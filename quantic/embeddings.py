"""One model and dimension for both indexing and query embeddings."""
import asyncio
import math

from google import genai
from google.genai import types

from quantic.config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, vertex_parameters


def client():
    return genai.Client(**vertex_parameters("us-central1"))


def vector(values):
    if len(values) != EMBEDDING_DIMENSIONS or any(
        isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
        for value in values
    ):
        raise ValueError("Embedding has an invalid dimension or value")
    scale = max(abs(value) for value in values)
    if not scale:
        raise ValueError("Embedding must not be zero")
    scaled = [value / scale for value in values]
    magnitude = math.sqrt(sum(value * value for value in scaled))
    return [value / magnitude for value in scaled]


def literal(values):
    return "[" + ",".join(str(value) for value in vector(values)) + "]"


def embed_documents(texts, title):
    results = []
    with client() as api:
        # Vertex gemini-embedding-001 accepts one input text per online request.
        for text in texts:
            response = api.models.embed_content(
                model=EMBEDDING_MODEL, contents=text,
                config=types.EmbedContentConfig(
                    task_type="RETRIEVAL_DOCUMENT", title=title,
                    output_dimensionality=EMBEDDING_DIMENSIONS,
                ),
            )
            if not response.embeddings or len(response.embeddings) != 1:
                raise RuntimeError("Embedding response count does not match input")
            results.append(vector(response.embeddings[0].values))
    return results


async def embed_query(text):
    query_client = await asyncio.to_thread(client)
    async with query_client.aio as api:
        response = await api.models.embed_content(
            model=EMBEDDING_MODEL, contents=text,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY", output_dimensionality=EMBEDDING_DIMENSIONS,
            ),
        )
    if not response.embeddings or len(response.embeddings) != 1:
        raise RuntimeError("Missing query embedding")
    return vector(response.embeddings[0].values)
