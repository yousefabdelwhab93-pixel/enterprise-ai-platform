
import os
from pathlib import Path
from dotenv import load_dotenv

from backend.app.integrations.embeddings.jina import JinaEmbeddingClient
from backend.app.services.document_processing.semantic_chunker import (
    SemanticChunker,
)

load_dotenv(Path.cwd() / ".env")

jina_client = JinaEmbeddingClient(
    api_key=os.environ["JINA_API_KEY"],
    model=os.getenv("JINA_EMBEDDING_MODEL", "jina-embeddings-v3"),
)

chunker = SemanticChunker(
    embedding_client=jina_client,
    similarity_threshold=0.30,
    max_chunk_size=1000,
)

text = """
Machine learning is a branch of artificial intelligence.
It allows computers to learn patterns from data.
Supervised learning uses labeled training examples.
Neural networks are commonly used in deep learning.

The human heart is a muscular organ.
It pumps blood throughout the human body.
Blood carries oxygen and nutrients to different organs.
The circulatory system includes the heart and blood vessels.
"""

chunks = chunker.chunk_text(text)

print("\nSemantic Chunking Test: SUCCESS")
print("Number of Chunks:", len(chunks))

for index, chunk in enumerate(chunks, start=1):
    print(f"\n--- Chunk {index} ---")
    print("Characters:", len(chunk))
    print(chunk)
