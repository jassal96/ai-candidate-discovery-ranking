"""Optional BGE-compatible local encoder with an ephemeral Chroma cosine index."""

from pathlib import Path
from uuid import uuid4

import numpy as np


def search_vectors(documents, query, model_path, *, encoder=None, client=None):
    if encoder is None:
        if not model_path or not Path(model_path).is_dir():
            raise ValueError("Choose an existing local embedding model directory")
        from sentence_transformers import SentenceTransformer

        encoder = SentenceTransformer(
            str(model_path), local_files_only=True, trust_remote_code=False
        )
    if client is None:
        import chromadb
        from chromadb.config import Settings

        client = chromadb.EphemeralClient(settings=Settings(anonymized_telemetry=False))
    name = "profiles-" + uuid4().hex
    index = client.create_collection(
        name, metadata={"hnsw:space": "cosine"}, embedding_function=None
    )
    try:
        for start in range(0, len(documents), 128):
            batch = documents[start : start + 128]
            vectors = encoder.encode(batch, normalize_embeddings=True, convert_to_numpy=True)
            index.add(ids=[str(start + i) for i in range(len(batch))], embeddings=vectors.tolist())
        vector = encoder.encode([query], normalize_embeddings=True, convert_to_numpy=True)
        response = index.query(
            query_embeddings=vector.tolist(), n_results=len(documents), include=["distances"]
        )
        scores = np.full(len(documents), np.nan)
        for key, distance in zip(response["ids"][0], response["distances"][0], strict=True):
            if not 0 <= int(key) < len(scores) or not np.isfinite(distance):
                raise ValueError("Invalid vector result")
            scores[int(key)] = 1 - distance
        if not np.isfinite(scores).all():
            raise ValueError("Incomplete vector results")
        return np.clip(scores, 0, 1)
    finally:
        client.delete_collection(name)
