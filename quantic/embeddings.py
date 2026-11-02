"""One model and dimension for both indexing and query embeddings."""
import math

from google import genai
from google.genai import types

from quantic.config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, secret


def client():
    return genai.Client(api_key=secret("GEMINI_API_KEY_FILE"), vertexai=False)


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
    with client() as api:
        response = api.models.embed_content(
            model=EMBEDDING_MODEL, contents=texts,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT", title=title,
                output_dimensionality=EMBEDDING_DIMENSIONS,
            ),
        )
    results = [vector(item.values) for item in response.embeddings or []]
    if len(results) != len(texts):
        raise RuntimeError("Embedding response count does not match input")
    return results


async def embed_query(text):
    async with client().aio as api:
        response = await api.models.embed_content(
            model=EMBEDDING_MODEL, contents=text,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY", output_dimensionality=EMBEDDING_DIMENSIONS,
            ),
        )
    if not response.embeddings or len(response.embeddings) != 1:
        raise RuntimeError("Missing query embedding")
    return vector(response.embeddings[0].values)
