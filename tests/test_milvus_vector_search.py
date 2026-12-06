
from uuid import uuid4

from backend.app.core.config import settings
from backend.app.integrations.embeddings.jina import (
    JinaEmbeddingClient,
)
from backend.app.integrations.vector_db.milvus import (
    MilvusDBClient,
)


def test_milvus_vector_search():

    jina = JinaEmbeddingClient(
        api_key=settings.JINA_API_KEY,
        model=settings.JINA_EMBEDDING_MODEL,
    )

    milvus = MilvusDBClient()

    documents = [
        "Artificial Intelligence enables machines to perform intelligent tasks.",
        "Machine Learning is a subset of Artificial Intelligence.",
        "Deep Learning uses neural networks with multiple layers.",
        "Natural Language Processing focuses on understanding human language.",
        "Vector databases store and retrieve high-dimensional embeddings.",
    ]

    tenant_id = str(uuid4())
    document_id = str(uuid4())

    try:
        # 1. Generate document embeddings
        embeddings = jina.embed_documents(documents)

        # 2. Prepare records
        chunks = []

        for index, (content, embedding) in enumerate(
            zip(documents, embeddings)
        ):
            chunks.append({
                "chunk_id": str(uuid4()),
                "tenant_id": tenant_id,
                "document_id": document_id,
                "chunk_index": index,
                "section_number": None,
                "embedding": embedding,
            })

        # 3. Insert the same vectors into all collections
        collections = {
            "benchmark_flat": "FLAT",
            "benchmark_hnsw": "HNSW",
            "benchmark_ivf_flat": "IVF_FLAT",
        }

        for collection_name, index_type in collections.items():

            insert_result = milvus.insert_chunks(
                collection_name=collection_name,
                chunks=chunks,
            )

            print(
                f"\n{collection_name} ({index_type})"
            )
            print("Inserted:", insert_result)

        # 4. Generate query embedding
        query = "What is the relationship between AI and Machine Learning?"

        query_embedding = jina.embed_query(query)

        # 5. Search in all three collections
        for collection_name, index_type in collections.items():

            results = milvus.search_chunks(
                collection_name=collection_name,
                query_embedding=query_embedding,
                tenant_id=tenant_id,
                index_type=index_type,
                limit=3,
            )

            print(f"\nSearch Results: {index_type}")

            for rank, hit in enumerate(results, start=1):
                print({
                    "rank": rank,
                    "chunk_id": hit["entity"]["chunk_id"],
                    "document_id": hit["entity"]["document_id"],
                    "chunk_index": hit["entity"]["chunk_index"],
                    "score": hit["distance"],
                })

            assert len(results) > 0

        print("\nInsert & Search Test Passed!")

    finally:
        milvus.close()


if __name__ == "__main__":
    test_milvus_vector_search()
