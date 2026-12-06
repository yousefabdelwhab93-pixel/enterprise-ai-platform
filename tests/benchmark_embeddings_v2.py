
import json
from pathlib import Path

import numpy as np

from tests.benchmark_dataset_v2 import generate_benchmark_chunks
from backend.app.core.config import settings
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient


BATCH_SIZE = 32
EMBEDDING_DIMENSION = 1024

CACHE_PATH = Path("tests/artifacts/jina_embeddings_v2.jsonl")


def load_cache():
    """Load previously generated embeddings."""
    cache = {}

    if CACHE_PATH.exists():
        with CACHE_PATH.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    record = json.loads(line)
                    cache[record["chunk_id"]] = record["embedding"]

    return cache


def generate_embeddings():
    chunks = generate_benchmark_chunks()

    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)

    cache = load_cache()

    print(f"Total chunks: {len(chunks)}")
    print(f"Cached embeddings: {len(cache)}")

    missing_chunks = [
        chunk for chunk in chunks
        if chunk["chunk_id"] not in cache
    ]

    print(f"Missing embeddings: {len(missing_chunks)}")

    if missing_chunks:
        client = JinaEmbeddingClient(
            api_key=settings.JINA_API_KEY,
            model=settings.JINA_EMBEDDING_MODEL,
        )

        with CACHE_PATH.open("a", encoding="utf-8") as file:
            for start in range(0, len(missing_chunks), BATCH_SIZE):
                batch = missing_chunks[start:start + BATCH_SIZE]

                texts = [chunk["text"] for chunk in batch]

                embeddings = client.embed_documents(texts)

                if len(embeddings) != len(batch):
                    raise ValueError("Embedding count does not match batch size")

                for chunk, embedding in zip(batch, embeddings):
                    if len(embedding) != EMBEDDING_DIMENSION:
                        raise ValueError(
                            f"Invalid embedding dimension for {chunk['chunk_id']}"
                        )

                    record = {
                        "chunk_id": chunk["chunk_id"],
                        "embedding": embedding,
                    }

                    file.write(json.dumps(record) + "\n")
                    cache[chunk["chunk_id"]] = embedding

                file.flush()

                print(
                    f"Generated {min(start + len(batch), len(missing_chunks))}"
                    f" / {len(missing_chunks)}"
                )

    ordered_embeddings = [
        cache[chunk["chunk_id"]]
        for chunk in chunks
    ]

    embedding_matrix = np.asarray(
        ordered_embeddings,
        dtype=np.float32,
    )

    if embedding_matrix.shape != (
        len(chunks),
        EMBEDDING_DIMENSION,
    ):
        raise ValueError(
            f"Unexpected embedding matrix shape: {embedding_matrix.shape}"
        )

    return chunks, embedding_matrix


def main():
    chunks, embeddings = generate_embeddings()

    print("\nEmbedding generation completed.")
    print(f"Chunks: {len(chunks)}")
    print(f"Embedding matrix shape: {embeddings.shape}")
    print(f"Cache path: {CACHE_PATH}")


if __name__ == "__main__":
    main()
