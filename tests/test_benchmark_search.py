
from backend.app.core.config import settings
from backend.app.integrations.vector_db.milvus import MilvusDBClient
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient


COLLECTIONS = {
    "FLAT": "benchmark_1000_flat",
    "HNSW": "benchmark_1000_hnsw",
    "IVF_FLAT": "benchmark_1000_ivf_flat",
}


def main():

    milvus = MilvusDBClient()

    jina = JinaEmbeddingClient(
        api_key=settings.JINA_API_KEY,
        model=settings.JINA_EMBEDDING_MODEL,
    )

    try:
        raw_client = milvus.connect()

        # Recover the tenant ID from the first collection.
        rows = raw_client.query(
            collection_name=COLLECTIONS["FLAT"],
            filter="chunk_index >= 0",
            output_fields=["tenant_id"],
            limit=1,
        )

        if not rows:
            raise RuntimeError("No benchmark records found.")

        tenant_id = rows[0]["tenant_id"]

        print("Tenant ID recovered successfully.")

        # Generate one query embedding.
        query = "What is supervised learning and how does it work?"

        query_embedding = jina.embed_query(query)

        print(f"Query embedding dimension: {len(query_embedding)}")

        # Search each index.
        for index_type, collection_name in COLLECTIONS.items():

            results = milvus.search_chunks(
                collection_name=collection_name,
                query_embedding=query_embedding,
                tenant_id=tenant_id,
                index_type=index_type,
                limit=5,
                embedding_dimension=1024,
            )

            print(f"\n{index_type} Results:")

            for rank, hit in enumerate(results, start=1):

                entity = hit.get("entity", hit)

                chunk_id = entity.get(
                    "chunk_id",
                    hit.get("id", "Unknown"),
                )

                topic = entity.get(
                    "section_number",
                    "Unknown",
                )

                score = hit.get(
                    "distance",
                    hit.get("score", "Unknown"),
                )

                print(
                    f"Rank {rank}: "
                    f"Topic={topic}, "
                    f"Chunk={chunk_id}, "
                    f"Score={score}"
                )

        print("\nBenchmark Search Test Passed!")

    finally:
        milvus.close()


if __name__ == "__main__":
    main()
