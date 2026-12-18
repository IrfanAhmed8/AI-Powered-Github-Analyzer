
import os
import uuid

import psycopg2
import hashlib
from dotenv import load_dotenv
from utils.embed_chunks import get_embedding


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

TABLE_NAME = "repo_chunks"

VECTOR_SIZE = 384


# --------------------------------
# DATABASE CONNECTION
# --------------------------------

def get_connection():

    if not DATABASE_URL:
        raise ValueError("DATABASE_URL is missing")

    return psycopg2.connect(DATABASE_URL)


# --------------------------------
# CREATE TABLE
# --------------------------------


def create_collection():

    query = """
    CREATE EXTENSION IF NOT EXISTS vector;

    CREATE TABLE IF NOT EXISTS repo_chunks (

        id UUID PRIMARY KEY,

        repo_name TEXT NOT NULL,

        file_name TEXT NOT NULL,

        file_path TEXT NOT NULL,

        language TEXT,

        document_type TEXT,

        chunk_id TEXT NOT NULL,

        chunk_type TEXT,

        chunk_name TEXT,

        parent_name TEXT,

        start_line INTEGER,

        end_line INTEGER,

        content TEXT NOT NULL,

        embedding VECTOR(384) NOT NULL,

        created_at TIMESTAMPTZ DEFAULT NOW(),

        updated_at TIMESTAMPTZ DEFAULT NOW(),

        UNIQUE(repo_name, file_path, chunk_id)
    );

    CREATE INDEX IF NOT EXISTS idx_repo_chunks_repo_name
    ON repo_chunks(repo_name);

    CREATE INDEX IF NOT EXISTS idx_repo_chunks_embedding
    ON repo_chunks
    USING hnsw (embedding vector_cosine_ops);

    CREATE INDEX IF NOT EXISTS idx_repo_chunks_file_path
    ON repo_chunks(repo_name, file_path);

    CREATE INDEX IF NOT EXISTS idx_repo_chunks_chunk_type
    ON repo_chunks(repo_name, chunk_type);

    """

    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(query)

        conn.commit()

        print("Neon database initialized successfully")

    finally:
        conn.close()



# --------------------------------
# DETERMINISTIC POINT ID
# --------------------------------

def generate_point_id(repo_name, file_path):

    unique_key = f"{repo_name}:{file_path}"

    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            unique_key
        )
    )


# --------------------------------
# UPSERT REPOSITORY FILES
# --------------------------------



def upsert_file_documents(repo_name, embedded_documents):

    if not embedded_documents:
        raise ValueError("No embedded documents provided")

    conn = get_connection()

    try:
        with conn.cursor() as cursor:

            # Get existing chunks for this repository
            cursor.execute("""
                SELECT file_path, chunk_id
                FROM repo_chunks
                WHERE repo_name = %s
            """, (repo_name,))

            existing_chunks = {
                (row[0], row[1])
                for row in cursor.fetchall()
            }

            current_chunks = set()

            inserted_count = 0
            updated_count = 0

            for document in embedded_documents:

                file_path = document["file_path"].replace("\\", "/")

                content = document["content"]
                chunk_type = document.get("chunk_type", "file")
                chunk_name = document.get("chunk_name", "")
                parent_name = document.get("parent_name", "")
                start_line = document.get("start_line")
                end_line = document.get("end_line")

                # Generate a deterministic ID for this chunk
                chunk_identity = (
                    f"{chunk_type}|{chunk_name}|{parent_name}|"
                    f"{start_line}|{end_line}|{content}"
                )

                chunk_id = hashlib.sha256(
                    chunk_identity.encode("utf-8")
                ).hexdigest()

                current_chunks.add((file_path, chunk_id))

                # Generate a stable UUID for this repository chunk
                point_id = uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"{repo_name}:{file_path}:{chunk_id}"
                )

                embedding = document["embedding"]

                if len(embedding) != VECTOR_SIZE:
                    raise ValueError(
                        f"Invalid embedding size for {file_path}: "
                        f"{len(embedding)}"
                    )

                embedding_string = (
                    "[" + ",".join(map(str, embedding)) + "]"
                )

                cursor.execute("""
                    INSERT INTO repo_chunks (
                        id,
                        repo_name,
                        file_name,
                        file_path,
                        language,
                        document_type,
                        chunk_id,
                        chunk_type,
                        chunk_name,
                        parent_name,
                        start_line,
                        end_line,
                        content,
                        embedding,
                        updated_at
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s,
                        %s::vector, NOW()
                    )
                    ON CONFLICT (repo_name, file_path, chunk_id)
                    DO UPDATE SET
                        file_name = EXCLUDED.file_name,
                        language = EXCLUDED.language,
                        document_type = EXCLUDED.document_type,
                        chunk_type = EXCLUDED.chunk_type,
                        chunk_name = EXCLUDED.chunk_name,
                        parent_name = EXCLUDED.parent_name,
                        start_line = EXCLUDED.start_line,
                        end_line = EXCLUDED.end_line,
                        content = EXCLUDED.content,
                        embedding = EXCLUDED.embedding,
                        updated_at = NOW()
                """, (
                    str(point_id),
                    repo_name,
                    document["file_name"],
                    file_path,
                    document.get("language"),
                    document.get("document_type"),
                    chunk_id,
                    chunk_type,
                    chunk_name,
                    parent_name,
                    start_line,
                    end_line,
                    content,
                    embedding_string
                ))

                if (file_path, chunk_id) in existing_chunks:
                    updated_count += 1
                else:
                    inserted_count += 1

            # Remove chunks that no longer exist in the latest analysis
            obsolete_chunks = existing_chunks - current_chunks

            for file_path, chunk_id in obsolete_chunks:
                cursor.execute("""
                    DELETE FROM repo_chunks
                    WHERE repo_name = %s
                      AND file_path = %s
                      AND chunk_id = %s
                """, (repo_name, file_path, chunk_id))

            deleted_count = len(obsolete_chunks)

        conn.commit()

        print(f"Repository: {repo_name}")
        print(f"Inserted: {inserted_count}")
        print(f"Updated: {updated_count}")
        print(f"Deleted: {deleted_count}")
        print(f"Total: {len(current_chunks)}")

    except Exception as e:
        conn.rollback()
        print("Error upserting chunks:", repr(e))
        raise

    finally:
        conn.close()



# --------------------------------
# SEARCH REPOSITORY FILES
# --------------------------------


def search_file_documents_qdrant(
    repo_name,
    query,
    top_k=5
):

    query_vector = get_embedding(
        query,
        input_type="query"
    )

    if len(query_vector) != VECTOR_SIZE:
        raise ValueError(
            "Query embedding dimension mismatch"
        )

    embedding_string = (
        "[" + ",".join(map(str, query_vector)) + "]"
    )

    conn = get_connection()

    try:

        with conn.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    file_name,
                    file_path,
                    language,
                    document_type,
                    chunk_id,
                    chunk_type,
                    chunk_name,
                    parent_name,
                    start_line,
                    end_line,
                    content,
                    1 - (embedding <=> %s::vector)
                    AS score

                FROM repo_chunks

                WHERE repo_name = %s

                ORDER BY embedding <=> %s::vector

                LIMIT %s
                """,

                (
                    embedding_string,
                    repo_name,
                    embedding_string,
                    top_k
                )
            )

            rows = cursor.fetchall()

        documents = []

        for row in rows:

            document = {
                "file_name": row[0],
                "file_path": row[1],
                "language": row[2],
                "document_type": row[3],
                "chunk_id": row[4],
                "chunk_type": row[5],
                "chunk_name": row[6],
                "parent_name": row[7],
                "start_line": row[8],
                "end_line": row[9],
                "content": row[10],
                "score": float(row[11])
            }

            documents.append(document)

            print(
                f"Score: {row[11]:.4f} | "
                f"Type: {row[5]} | "
                f"Name: {row[6]} | "
                f"File: {row[1]}"
            )

        return documents

    finally:

        conn.close()
