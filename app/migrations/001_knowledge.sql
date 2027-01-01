BEGIN;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

SELECT NOT EXISTS (
    SELECT 1 FROM schema_migrations WHERE version = 1
) AS apply_migration \gset

\if :apply_migration

CREATE TABLE documents (
    document_id TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    source TEXT NOT NULL,
    domain TEXT NOT NULL
        CHECK (domain IN ('aml', 'kyc')),
    access_level TEXT NOT NULL
        CHECK (access_level IN ('employee', 'analyst')),

    is_current BOOLEAN NOT NULL,
    effective_date DATE NOT NULL,

    checksum TEXT NOT NULL,
    embedding_model TEXT NOT NULL,
    embedding_revision TEXT NOT NULL,

    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE document_chunks (
    chunk_id TEXT PRIMARY KEY,

    document_id TEXT NOT NULL
        REFERENCES documents(document_id)
        ON DELETE CASCADE,

    section TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    content TEXT NOT NULL,

    embedding VECTOR(1024) NOT NULL,

    search_vector TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english', content)
    ) STORED,

    UNIQUE (document_id, ordinal)
);

CREATE INDEX idx_chunks_document
    ON document_chunks(document_id);

CREATE INDEX idx_chunks_search
    ON document_chunks USING GIN(search_vector);

GRANT SELECT, INSERT, UPDATE, DELETE
    ON documents, document_chunks
    TO meridian_app;

INSERT INTO schema_migrations(version)
VALUES (1);

\endif

COMMIT;