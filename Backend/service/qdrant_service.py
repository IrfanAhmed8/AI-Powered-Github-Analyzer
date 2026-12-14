
import os
import uuid

import psycopg2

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

        content TEXT NOT NULL,

        embedding VECTOR(384) NOT NULL,

        created_at TIMESTAMPTZ DEFAULT NOW(),

        updated_at TIMESTAMPTZ DEFAULT NOW(),

        UNIQUE(repo_name, file_path)
    );

    CREATE INDEX IF NOT EXISTS idx_repo_chunks_repo_name
    ON repo_chunks(repo_name);

    CREATE INDEX IF NOT EXISTS idx_repo_chunks_embedding
    ON repo_chunks
    USING hnsw (embedding vector_cosine_ops);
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
        raise ValueError(
            "No documents received. "
            "Skipping repository synchronization."
        )

    conn = get_connection()

    try:

        with conn.cursor() as cursor:

            # Get existing files
            cursor.execute(
                """
                SELECT file_path
                FROM repo_chunks
                WHERE repo_name = %s
                """,
                (repo_name,)
            )

            existing_paths = {
                row[0] for row in cursor.fetchall()
            }

            current_paths = set()

            inserted_count = 0
            updated_count = 0

            # Insert or update files
            for document in embedded_documents:

                file_path = document["file_path"].replace(
                    "\\", "/"
                )

                current_paths.add(file_path)

                point_id = generate_point_id(
                    repo_name,
                    file_path
                )

                embedding = document["embedding"]

                if len(embedding) != VECTOR_SIZE:
                    raise ValueError(
                        f"Invalid embedding dimension for {file_path}"
                    )

                embedding_string = (
                    "[" + ",".join(map(str, embedding)) + "]"
                )

                cursor.execute(
                    """
                    INSERT INTO repo_chunks (

                        id,
                        repo_name,
                        file_name,
                        file_path,
                        language,
                        document_type,
                        content,
                        embedding,
                        updated_at

                    )

                    VALUES (

                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s::vector,
                        NOW()

                    )

                    ON CONFLICT (repo_name, file_path)

                    DO UPDATE SET

                        id = EXCLUDED.id,
                        file_name = EXCLUDED.file_name,
                        language = EXCLUDED.language,
                        document_type = EXCLUDED.document_type,
                        content = EXCLUDED.content,
                        embedding = EXCLUDED.embedding,
                        updated_at = NOW()
                    """,

                    (
                        point_id,
                        repo_name,
                        document["file_name"],
                        file_path,
                        document["language"],
                        document["document_type"],
                        document["content"],
                        embedding_string
                    )
                )

                if file_path in existing_paths:
                    updated_count += 1
                else:
                    inserted_count += 1

            # Delete files no longer present
            obsolete_paths = list(
                existing_paths - current_paths
            )

            deleted_count = 0

            if obsolete_paths:

                cursor.execute(
                    """
                    DELETE FROM repo_chunks

                    WHERE repo_name = %s

                    AND file_path = ANY(%s)
                    """,

                    (
                        repo_name,
                        obsolete_paths
                    )
                )

                deleted_count = cursor.rowcount

        # Commit all changes together
        conn.commit()

        print("--------------------------------")

        print(f"Repository: {repo_name}")

        print(f"Inserted: {inserted_count}")

        print(f"Updated: {updated_count}")

        print(f"Deleted: {deleted_count}")

        print(f"Total: {len(current_paths)}")

        print("--------------------------------")

        return {

            "inserted": inserted_count,

            "updated": updated_count,

            "deleted": deleted_count,

            "total": len(current_paths)

        }

    except Exception:

        conn.rollback()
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

    query_vector = get_embedding(query, input_type="passage")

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

            documents.append({

                "file_name": row[0],

                "file_path": row[1],

                "language": row[2],

                "document_type": row[3],

                "content": row[4],

                "score": float(row[5])

            })

            print(
                f"Score: {row[5]:.4f}, "
                f"File: {row[1]}"
            )

        return documents

    finally:

        conn.close()
