
from backend.app.core.config import settings
from backend.app.integrations.embeddings.jina import (
    JinaEmbeddingClient,
)


def test_jina_embeddings():

    jina = JinaEmbeddingClient(
        api_key=settings.JINA_API_KEY,
        model=settings.JINA_EMBEDDING_MODEL,
    )

    documents = [
        "Artificial Intelligence enables machines to perform intelligent tasks.",
        "Machine Learning is a subset of Artificial Intelligence.",
        "Deep Learning uses neural networks with multiple layers.",
        "Natural Language Processing focuses on understanding human language.",
        "Vector databases store and retrieve high-dimensional embeddings.",
    ]

    # 1. Generate document embeddings
    document_embeddings = jina.embed_documents(documents)

    print("\nDocument Embeddings:")
    print("Number of documents:", len(document_embeddings))
    print("Embedding dimension:", len(document_embeddings[0]))

    # 2. Generate query embedding
    query = "What is the relationship between AI and Machine Learning?"

    query_embedding = jina.embed_query(query)

    print("\nQuery Embedding:")
    print("Embedding dimension:", len(query_embedding))

    # 3. Validate dimensions
    assert len(document_embeddings) == len(documents)

    assert all(
        len(embedding) == 1024
        for embedding in document_embeddings
    )

    assert len(query_embedding) == 1024

    print("\nJina Embeddings Test Passed!")


if __name__ == "__main__":
    test_jina_embeddings()
