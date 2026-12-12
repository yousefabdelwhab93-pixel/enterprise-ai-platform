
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


# English-only, Arabic-only, and mixed-language content.
# All sentences are embedded together in one API request.
text = """
Machine learning is a branch of artificial intelligence.
It allows computers to learn patterns from data.
Supervised learning uses labeled training examples.

إدارة المستخدمين مهمة في الأنظمة متعددة المستأجرين.
تسمح الصلاحيات بتحديد أدوار المستخدمين والتحكم في الوصول.
تساعد معالجة المستندات على استخراج المعلومات وتنظيمها.

The platform supports البحث الدلالي باستخدام Jina embeddings.
يستطيع النظام استرجاع information from both Arabic and English documents.
Hybrid retrieval combines dense search and BM25.
"""


print("\nStarting multilingual semantic chunking...")

chunks = chunker.chunk_text(text)

if not chunks:
    raise RuntimeError("Semantic chunking returned no chunks.")

combined_text = " ".join(chunks)

# Verify that content from all three language cases is preserved.
required_phrases = [
    "Machine learning",
    "Supervised learning",
    "إدارة المستخدمين",
    "تحديد أدوار المستخدمين",
    "البحث الدلالي",
    "Arabic and English documents",
    "Hybrid retrieval",
]

for phrase in required_phrases:
    if phrase not in combined_text:
        raise AssertionError(
            f"Missing content after chunking: {phrase}"
        )


print("\nMultilingual Semantic Chunking: SUCCESS")
print("Number of Chunks:", len(chunks))

for index, chunk in enumerate(chunks, start=1):
    print(f"\n--- Chunk {index} ---")
    print("Characters:", len(chunk))
    print(chunk)
