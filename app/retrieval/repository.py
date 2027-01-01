import os

from contextlib import contextmanager

import psycopg

from dotenv import load_dotenv
from pgvector.psycopg import register_vector


@contextmanager
def connect():

    load_dotenv(interpolate=False)

    with psycopg.connect(
        host="127.0.0.1",
        port=5433,
        dbname="meridian",
        user="meridian_app",
        password=os.environ["MERIDIAN_DB_APP_PASSWORD"],
        connect_timeout=5,
    ) as conn:

        register_vector(conn)
        yield conn

 
class KnowledgeRepository:

    def replace_document(self, metadata: dict, chunks: list):

        with connect() as conn:

            conn.execute(
                """
                INSERT INTO documents (
                    document_id, version, source, domain,
                    access_level, is_current, effective_date,
                    checksum, embedding_model, embedding_revision
                )
                VALUES (
                    %(document_id)s, %(version)s, %(source)s,
                    %(domain)s, %(access_level)s,
                    %(is_current)s, %(effective_date)s,
                    %(checksum)s, %(embedding_model)s,
                    %(embedding_revision)s
                )
                ON CONFLICT (document_id) DO UPDATE SET
                    version = EXCLUDED.version,
                    source = EXCLUDED.source,
                    domain = EXCLUDED.domain,
                    access_level = EXCLUDED.access_level,
                    is_current = EXCLUDED.is_current,
                    effective_date = EXCLUDED.effective_date,
                    checksum = EXCLUDED.checksum,
                    embedding_model = EXCLUDED.embedding_model,
                    embedding_revision = EXCLUDED.embedding_revision,
                    ingested_at = NOW()
                """,
                metadata,
            )

            conn.execute(
                """
                DELETE FROM document_chunks
                WHERE document_id = %s
                """,
                (metadata["document_id"],),
            )

            with conn.cursor() as cursor:

                cursor.executemany(
                    """
                    INSERT INTO document_chunks (
                        chunk_id, document_id, section,
                        ordinal, content, embedding
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    chunks,
                )