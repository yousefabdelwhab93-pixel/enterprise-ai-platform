
import os
from pathlib import Path

from dotenv import load_dotenv

from backend.app.integrations.embeddings.jina import (
    JinaEmbeddingClient,
)


load_dotenv(Path.cwd() / ".env")

client = JinaEmbeddingClient(
    api_key=os.getenv("JINA_API_KEY"),
    model=os.getenv("JINA_EMBEDDING_MODEL"),
)

def test_jina_embedding_client():

    documents = [
        "RAG combines retrieval with language generation.",
        "Semantic chunking groups text based on meaning.",
    ]

    document_embeddings = client.embed_documents(documents)

    query_embedding = client.embed_query(
        "What is semantic chunking?"
    )

    assert len(document_embeddings) == 2
    assert len(document_embeddings[0]) == 1024
    assert len(query_embedding) == 1024

    print("Jina Embedding Client Test Passed")
    print("Document Embeddings:", len(document_embeddings))
    print("Document Dimensions:", len(document_embeddings[0]))
    print("Query Dimensions:", len(query_embedding))


if __name__ == "__main__":
    test_jina_embedding_client()
