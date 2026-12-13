
import os
import requests

from dotenv import load_dotenv

load_dotenv()

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "nvidia/nemotron-3.5-embed-1b"
)

EMBEDDING_DIMENSIONS = int(
    os.getenv("EMBEDDING_DIMENSIONS", "384")
)

NVIDIA_EMBEDDING_URL = (
    "https://integrate.api.nvidia.com/v1/embeddings"
)


# --------------------------------
# GENERATE EMBEDDING
# --------------------------------

def get_embedding(text, input_type="passage"):

    if not NVIDIA_API_KEY:
        raise ValueError("NVIDIA_API_KEY is missing")

    if input_type not in ("passage", "query"):
        raise ValueError("Invalid input_type")

    if not text or not text.strip():
        raise ValueError("Embedding input cannot be empty")

    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    payload = {

        "input": text,

        "model": EMBEDDING_MODEL,

        "input_type": input_type,

        "encoding_format": "float",

        "dimensions": EMBEDDING_DIMENSIONS,

        "embedding_type": "float",

        "truncate": "END"

    }

    response = requests.post(
        NVIDIA_EMBEDDING_URL,
        headers=headers,
        json=payload,
        timeout=90
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"NVIDIA embedding error: "
            f"{response.status_code} - {response.text}"
        )

    result = response.json()

    embedding = result["data"][0]["embedding"]

    if len(embedding) != EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Expected {EMBEDDING_DIMENSIONS} dimensions, "
            f"received {len(embedding)}"
        )

    return embedding


# --------------------------------
# EMBED REPOSITORY FILES
# --------------------------------

def embed_chunks(documents):

    embedded_chunks = []

    for chunk in documents:

        embedding_text = f"""
        File Path: {chunk['file_path']}

        File Name: {chunk['file_name']}

        Language: {chunk['language']}

        Code:
        {chunk['content']}
        """

        embedding = get_embedding(
            embedding_text,
            input_type="passage"
        )

        chunk_with_embedding = {
            **chunk,
            "embedding": embedding
        }

        embedded_chunks.append(chunk_with_embedding)

    return embedded_chunks
