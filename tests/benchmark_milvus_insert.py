
from uuid import uuid4, uuid5, NAMESPACE_DNS

from tests.benchmark_embeddings import generate_embeddings
from backend.app.integrations.vector_db.milvus import MilvusDBClient


COLLECTIONS = {
    "FLAT": "benchmark_1000_flat",
    "HNSW": "benchmark_1000_hnsw",
    "IVF_FLAT": "benchmark_1000_ivf_flat",
}

EMBEDDING_DIMENSION = 1024


def main():

    # Load the dataset and cached embeddings.
    # No new Jina API calls should be needed.
    chunks, embedding_matrix = generate_embeddings()

    print("\nPreparing Milvus records...")

    # One tenant for this isolated benchmark.
    tenant_id = str(uuid4())

    # Each topic acts as a separate document.
    document_ids = {
        topic_id: str(
            uuid5(NAMESPACE_DNS, f"benchmark-document:{topic_id}")
        )
        for topic_id in {chunk["topic_id"] for chunk in chunks}
    }

    milvus_records = []

    for chunk, embedding in zip(chunks, embedding_matrix):

        milvus_records.append({
            "chunk_id": chunk["chunk_id"],
            "tenant_id": tenant_id,
            "document_id": document_ids[chunk["topic_id"]],
            "chunk_index": chunk["chunk_index"],
            "section_number": chunk["topic_id"],
            "embedding": embedding.tolist(),
        })

    assert len(milvus_records) == 1000

    client = MilvusDBClient()

    try:
        for index_type, collection_name in COLLECTIONS.items():

            # Never silently insert duplicate benchmark data.
            if client.has_collection(collection_name):
                raise RuntimeError(
                    f"{collection_name} already exists. "
                    "Use a new collection name for a fresh benchmark."
                )

            print(f"\nCreating {collection_name} ({index_type})...")

            created = client.create_vector_collection(
                collection_name=collection_name,
                index_type=index_type,
                embedding_dimension=EMBEDDING_DIMENSION,
                metric_type="COSINE",
            )

            if not created:
                raise RuntimeError(
                    f"Could not create {collection_name}"
                )

            result = client.insert_chunks(
                collection_name=collection_name,
                chunks=milvus_records,
                embedding_dimension=EMBEDDING_DIMENSION,
            )

            print(f"Inserted: {result['insert_count']}")

            client.load_collection(collection_name)

            print(f"{collection_name}: Loaded successfully")

        print("\nAll Benchmark Collections Created Successfully!")

    finally:
        client.close()


if __name__ == "__main__":
    main()
