import os
import uuid

from dotenv import load_dotenv

from qdrant_client import QdrantClient
from qdrant_client.models import (
    PointStruct,
    VectorParams,
    Distance,
    Filter,
    FieldCondition,
    MatchValue,
    PointIdsList
)

from utils.embed_chunks import get_embedding


load_dotenv()

QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

COLLECTION_NAME = "repo_chunks"
VECTOR_SIZE = 384
BATCH_SIZE = 100


# --------------------------------
# QDRANT CONNECTION
# --------------------------------

if QDRANT_URL:

    client = QdrantClient(
        url=QDRANT_URL,
        api_key=QDRANT_API_KEY
    )

    print("Connected to Qdrant Cloud")

else:

    client = QdrantClient(
        host="localhost",
        port=6333
    )

    print("Connected to Local Docker Qdrant")


# --------------------------------
# CREATE COLLECTION
# --------------------------------

def create_collection():

    collections = client.get_collections()

    existing = [
        c.name for c in collections.collections
    ]

    if COLLECTION_NAME not in existing:

        client.create_collection(
            collection_name=COLLECTION_NAME,

            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE
            )
        )

        print("Collection created")

    else:

        print("Collection already exists")


# --------------------------------
# REPOSITORY FILTER
# --------------------------------

def get_repo_filter(repo_name):

    return Filter(
        must=[
            FieldCondition(
                key="repo_name",
                match=MatchValue(value=repo_name)
            )
        ]
    )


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
# GET ALL EXISTING REPOSITORY IDS
# --------------------------------

def get_existing_point_ids(repo_name):

    existing_ids = set()

    offset = None

    while True:

        records, next_offset = client.scroll(
            collection_name=COLLECTION_NAME,

            scroll_filter=get_repo_filter(repo_name),

            limit=256,

            offset=offset,

            with_payload=False,

            with_vectors=False
        )

        for record in records:

            existing_ids.add(str(record.id))

        if next_offset is None:
            break

        offset = next_offset

    return existing_ids


# --------------------------------
# DELETE OBSOLETE POINTS
# --------------------------------

def delete_obsolete_points(repo_name, current_ids):

    existing_ids = get_existing_point_ids(repo_name)

    obsolete_ids = existing_ids - current_ids

    if not obsolete_ids:

        print("No obsolete points found")

        return 0

    obsolete_ids = list(obsolete_ids)

    for i in range(0, len(obsolete_ids), BATCH_SIZE):

        batch = obsolete_ids[i:i + BATCH_SIZE]

        client.delete(
            collection_name=COLLECTION_NAME,

            points_selector=PointIdsList(
                points=batch
            ),

            wait=True
        )

    print(f"Deleted {len(obsolete_ids)} obsolete points")

    return len(obsolete_ids)


# --------------------------------
# UPSERT REPOSITORY FILES
# --------------------------------

def upsert_file_documents(repo_name, embedded_documents):

    # Capture existing IDs before updating
    existing_ids = get_existing_point_ids(repo_name)

    points = []

    current_ids = set()

    for document in embedded_documents:

        file_path = document["file_path"].replace("\\", "/")

        point_id = generate_point_id(
            repo_name,
            file_path
        )

        current_ids.add(point_id)

        point = PointStruct(

            id=point_id,

            vector=document["embedding"],

            payload={

                "repo_name": repo_name,

                "file_name": document["file_name"],

                "file_path": file_path,

                "language": document["language"],

                "document_type": document["document_type"],

                "content": document["content"]

            }
        )

        points.append(point)

    # Upsert in batches
    for i in range(0, len(points), BATCH_SIZE):

        batch = points[i:i + BATCH_SIZE]

        client.upsert(
            collection_name=COLLECTION_NAME,

            points=batch,

            wait=True
        )

    # Remove deleted files and obsolete old chunk points
    deleted_count = delete_obsolete_points(
        repo_name,
        current_ids
    )

    inserted_count = len(current_ids - existing_ids)

    updated_count = len(current_ids & existing_ids)

    print("--------------------------------")

    print(f"Repository: {repo_name}")

    print(f"Inserted: {inserted_count}")

    print(f"Updated: {updated_count}")

    print(f"Deleted: {deleted_count}")

    print(f"Total indexed: {len(current_ids)}")

    print("--------------------------------")

    return {
        "inserted": inserted_count,
        "updated": updated_count,
        "deleted": deleted_count,
        "total": len(current_ids)
    }


# --------------------------------
# SEARCH REPOSITORY FILES
# --------------------------------

def search_file_documents_qdrant(
    repo_name,
    query,
    top_k=5
):

    query_vector = get_embedding(query)

    results = client.query_points(

        collection_name=COLLECTION_NAME,

        query=query_vector,

        limit=top_k,

        query_filter=get_repo_filter(repo_name)
    )

    documents = []

    for result in results.points:

        payload = result.payload

        documents.append({

            "content": payload["content"],

            "file_name": payload["file_name"],

            "file_path": payload["file_path"],

            "language": payload["language"],

            "score": result.score

        })

        print(
            f"Score: {result.score:.4f}, "
            f"File: {payload['file_path']}"
        )

    return documents
