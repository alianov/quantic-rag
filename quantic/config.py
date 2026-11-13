"""Local environment credentials; production uses mounted files and Vertex ADC."""
import os
from pathlib import Path

import google.auth

ROOT = Path(__file__).resolve().parents[1]
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768


def model_parameters(location):
    if os.environ.get("APP_ENV") == "local":
        key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not key:
            raise RuntimeError("GEMINI_API_KEY is not configured for local mode")
        # LangChain's Developer API client re-reads these SDK environment flags.
        os.environ.update(GOOGLE_GENAI_USE_VERTEXAI="false", GOOGLE_GENAI_USE_ENTERPRISE="false")
        return dict(vertexai=False, api_key=key)
    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "").strip()
    if not project:
        raise RuntimeError("GOOGLE_CLOUD_PROJECT is not configured")
    credentials, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"], quota_project_id=project,
    )
    return dict(vertexai=True, api_key=None, project=project, location=location, credentials=credentials)


def secret(variable):
    if os.environ.get("APP_ENV") == "local":
        value = os.environ.get(variable, "").strip()
    else:
        variable += "_FILE"
        path = os.environ.get(variable)
        if not path:
            raise RuntimeError(f"{variable} is not configured")
        value = Path(path).read_text().strip()
    if not value or "\n" in value or "\r" in value:
        raise RuntimeError(f"{variable} must contain one nonempty line")
    return value


def database_parameters(migrator=False):
    return dict(
        host=os.environ.get("DATABASE_HOST", "postgres"),
        port=int(os.environ.get("DATABASE_PORT", "5432")),
        dbname=os.environ.get("DATABASE_NAME", "quantic_rag"),
        user="quantic_migrator" if migrator else "quantic_runtime",
        password=secret("DATABASE_MIGRATOR_PASSWORD" if migrator else "DATABASE_PASSWORD"),
        connect_timeout=5,
        options="-c statement_timeout=10000 -c lock_timeout=5000",
    )


def corpus_directory():
    return Path(os.environ.get("CORPUS_DIR", ROOT / "corpus")).resolve()


def mock_directory():
    return Path(os.environ.get("MOCK_DATA_DIR", ROOT / "mock_data")).resolve()


def limits():
    calls = int(os.environ.get("AGENT_MAX_TOOL_CALLS", "8"))
    seconds = float(os.environ.get("AGENT_TIMEOUT_SECONDS", "60"))
    if not 1 <= calls <= 8 or not 0 < seconds <= 60:
        raise ValueError("Agent limits must be 1–8 tool calls and at most 60 seconds")
    return calls, seconds
