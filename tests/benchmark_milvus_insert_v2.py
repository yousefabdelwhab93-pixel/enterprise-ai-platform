
import uuid
from uuid import uuid5, NAMESPACE_DNS

from tests.benchmark_embeddings_v2 import generate_embeddings
from backend.app.integrations.vector_db.milvus import MilvusDBClient


COLLECTIONS = {
    "FLAT": "benchmark_v2_10000_flat",
    "HNSW": "benchmark_v2_10000_hnsw",
    "IVF_FLAT": "benchmark_v2_10000_ivf_flat",
}

EMBEDDING_DIMENSION = 1024
INSERT_BATCH_SIZE = 500


def main():
    print("Loading cached Jina embeddings...")

    chunks, embedding_matrix = generate_embeddings()

    print(f"Loaded chunks: {len(chunks)}")
    print(f"Embedding matrix: {embedding_matrix.shape}")

    if len(chunks) != 10000:
        raise ValueError("Expected exactly 10,000 chunks")

    tenant_id = str(uuid.uuid4())

    print(f"\nBenchmark tenant ID: {tenant_id}")

    db = MilvusDBClient()

    try:
        db.connect()

        # Check that none of the target collections already exists.
        for collection_name in COLLECTIONS.values():
            if db.has_collection(collection_name):
                raise RuntimeError(
                    f"Collection already exists: {collection_name}. "
                    "Stopping to avoid duplicate insertion."
                )

        # Prepare records once, then reuse them for all indexes.
        records = []

        document_ids = {
            topic_id: str(
                uuid5(NAMESPACE_DNS, f"benchmark-v2-document:{topic_id}")
            )
            for topic_id in {chunk["topic_id"] for chunk in chunks}
        }

        for index, chunk in enumerate(chunks):
            records.append({
                "chunk_id": chunk["chunk_id"],
                "tenant_id": tenant_id,
                "document_id": document_ids[chunk["topic_id"]],
                "chunk_index": chunk["chunk_index"],
                "section_number": chunk["topic_id"],
                "embedding": embedding_matrix[index].tolist(),
            })

        print(f"\nPrepared records: {len(records)}")

        for index_type, collection_name in COLLECTIONS.items():
            print(f"\nCreating collection: {collection_name}")

            created = db.create_vector_collection(
                collection_name=collection_name,
                index_type=index_type,
                embedding_dimension=EMBEDDING_DIMENSION,
                metric_type="COSINE",
            )

            if not created:
                raise RuntimeError(
                    f"Could not create collection: {collection_name}"
                )

            print(f"Inserting into {collection_name}...")

            total_inserted = 0

            for start in range(0, len(records), INSERT_BATCH_SIZE):
                batch = records[start:start + INSERT_BATCH_SIZE]

                result = db.insert_chunks(
                    collection_name=collection_name,
                    chunks=batch,
                    embedding_dimension=EMBEDDING_DIMENSION,
                )

                inserted = result.get("insert_count", 0)
                total_inserted += inserted

                print(
                    f"{collection_name}: "
                    f"{total_inserted}/{len(records)} inserted"
                )

            db.load_collection(collection_name)

            print(
                f"Completed {collection_name}: "
                f"{total_inserted} vectors"
            )

            if total_inserted != len(records):
                raise RuntimeError(
                    f"Incomplete insertion in {collection_name}"
                )

        print("\nAll benchmark collections created successfully.")
        print(f"Tenant ID: {tenant_id}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
