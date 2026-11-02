CREATE TABLE IF NOT EXISTS app.policy_versions (
    version_id text PRIMARY KEY,
    document_id text NOT NULL,
    title text NOT NULL,
    source_path text NOT NULL,
    content_hash text NOT NULL,
    embedding_model text NOT NULL CHECK (embedding_model = 'gemini-embedding-001'),
    embedding_dimensions integer NOT NULL CHECK (embedding_dimensions = 768),
    active boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS policy_one_active_version
    ON app.policy_versions(document_id) WHERE active;
CREATE TABLE IF NOT EXISTS app.policy_chunks (
    chunk_id text PRIMARY KEY,
    version_id text NOT NULL REFERENCES app.policy_versions(version_id) ON DELETE CASCADE,
    ordinal integer NOT NULL CHECK (ordinal >= 0),
    section text NOT NULL,
    page_start integer CHECK (page_start > 0),
    page_end integer CHECK (page_end >= page_start),
    content text NOT NULL CHECK (length(content) > 0),
    embedding public.vector(768) NOT NULL,
    UNIQUE (version_id, ordinal),
    CHECK ((page_start IS NULL) = (page_end IS NULL))
);
