
import json
from pathlib import Path

import numpy as np

from backend.app.core.config import settings
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient
from tests.benchmark_dataset import generate_benchmark_chunks


BATCH_SIZE = 32
EMBEDDING_DIMENSION = 1024

CACHE_DIR = Path("tests/artifacts")
CACHE_FILE = CACHE_DIR / "jina_embeddings.jsonl"


def load_cached_embeddings():
    """Load previously generated embeddings from the JSONL cache."""

    cached = {}

    if not CACHE_FILE.exists():
        return cached

    with CACHE_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            try:
                record = json.loads(line)
                cached[record["chunk_id"]] = record["embedding"]
            except (json.JSONDecodeError, KeyError):
                continue

    return cached


def generate_embeddings():

    chunks = generate_benchmark_chunks(chunks_per_topic=100)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    client = JinaEmbeddingClient(
        api_key=settings.JINA_API_KEY,
        model=settings.JINA_EMBEDDING_MODEL,
    )

    cached = load_cached_embeddings()

    print(f"Total chunks: {len(chunks)}")
    print(f"Cached embeddings: {len(cached)}")

    missing_chunks = [
        chunk for chunk in chunks
        if chunk["chunk_id"] not in cached
    ]

    print(f"Embeddings to generate: {len(missing_chunks)}")

    # Generate only missing embeddings.
    with CACHE_FILE.open("a", encoding="utf-8") as file:

        for start in range(0, len(missing_chunks), BATCH_SIZE):

            batch = missing_chunks[start:start + BATCH_SIZE]

            texts = [chunk["text"] for chunk in batch]

            embeddings = client.embed_documents(texts)

            if len(embeddings) != len(batch):
                raise ValueError("Embedding count mismatch.")

            for chunk, embedding in zip(batch, embeddings):

                if len(embedding) != EMBEDDING_DIMENSION:
                    raise ValueError(
                        f"Unexpected embedding dimension: {len(embedding)}"
                    )

                record = {
                    "chunk_id": chunk["chunk_id"],
                    "embedding": embedding,
                }

                file.write(json.dumps(record) + "\n")

                cached[chunk["chunk_id"]] = embedding

            file.flush()

            print(
                f"Generated {min(start + BATCH_SIZE, len(missing_chunks))}"
                f"/{len(missing_chunks)} new embeddings"
            )

    # Restore the original dataset order.
    embedding_matrix = np.array(
        [cached[chunk["chunk_id"]] for chunk in chunks],
        dtype=np.float32,
    )

    assert embedding_matrix.shape == (
        len(chunks),
        EMBEDDING_DIMENSION,
    )

    print("\nBenchmark Embeddings Generated Successfully")
    print(f"Embedding matrix shape: {embedding_matrix.shape}")
    print(f"Embedding dimension: {embedding_matrix.shape[1]}")
    print(f"Cache file: {CACHE_FILE}")

    return chunks, embedding_matrix


if __name__ == "__main__":
    generate_embeddings()
