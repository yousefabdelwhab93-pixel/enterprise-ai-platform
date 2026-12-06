
import json
import uuid
from pathlib import Path

from backend.app.integrations.vector_db.milvus import MilvusDBClient


COLLECTION = "test_multi_tenant_isolation"

QUERY_CACHE = Path(
    "tests/artifacts/benchmark_query_embeddings.json"
)

EMBEDDING_DIMENSION = 1024
TOP_K = 5


def main():

    milvus = MilvusDBClient()

    try:
        client = milvus.connect()

        # --------------------------------------------------
        # 1. Load existing query embeddings
        # --------------------------------------------------

        if not QUERY_CACHE.exists():
            raise FileNotFoundError(
                f"Query cache not found: {QUERY_CACHE}"
            )

        with QUERY_CACHE.open("r", encoding="utf-8") as file:
            embeddings = json.load(file)

        query = "How does retrieval augmented generation work?"
        query_embedding = embeddings[query]

        if len(query_embedding) != EMBEDDING_DIMENSION:
            raise ValueError("Invalid embedding dimension.")

        print("Starting Multi-Tenant Isolation Test...\n")

        # --------------------------------------------------
        # 2. Create two different tenants
        # --------------------------------------------------

        tenant_a = str(uuid.uuid4())
        tenant_b = str(uuid.uuid4())

        print(f"Tenant A: {tenant_a}")
        print(f"Tenant B: {tenant_b}\n")

        # --------------------------------------------------
        # 3. Create a separate test collection
        # --------------------------------------------------

        if milvus.has_collection(COLLECTION):
            print("Removing previous test collection...")
            client.drop_collection(collection_name=COLLECTION)

        created = milvus.create_vector_collection(
            collection_name=COLLECTION,
            index_type="HNSW",
            embedding_dimension=EMBEDDING_DIMENSION,
            metric_type="COSINE",
        )

        if not created:
            raise RuntimeError("Could not create test collection.")

        print("Test collection created.")

        # --------------------------------------------------
        # 4. Prepare records for both tenants
        # --------------------------------------------------

        records = []

        for tenant_id, tenant_name in [
            (tenant_a, "tenant_a"),
            (tenant_b, "tenant_b"),
        ]:

            for index in range(2):

                records.append({
                    "chunk_id": str(uuid.uuid4()),
                    "tenant_id": tenant_id,
                    "document_id": str(uuid.uuid4()),
                    "chunk_index": index,
                    "section_number": tenant_name,
                    "embedding": query_embedding,
                })

        # --------------------------------------------------
        # 5. Insert records
        # --------------------------------------------------

        insert_result = client.insert(
            collection_name=COLLECTION,
            data=records,
        )

        print(f"Inserted records: {insert_result['insert_count']}")

        client.flush(collection_name=COLLECTION)

        milvus.load_collection(COLLECTION)

        print("Records inserted and collection loaded.\n")

        # --------------------------------------------------
        # 6. Search as Tenant A
        # --------------------------------------------------

        results_a = milvus.search_chunks(
            collection_name=COLLECTION,
            query_embedding=query_embedding,
            tenant_id=tenant_a,
            index_type="HNSW",
            limit=TOP_K,
            embedding_dimension=EMBEDDING_DIMENSION,
        )

        print("Test 1: Tenant A Search")
        print(f"Results: {len(results_a)}")

        if len(results_a) != 2:
            raise AssertionError(
                f"Tenant A expected 2 results, got {len(results_a)}"
            )

        for result in results_a:

            entity = result.get("entity", result)

            if entity.get("tenant_id") != tenant_a:
                raise AssertionError(
                    "Tenant A accessed another tenant's data!"
                )

        print("PASSED: Tenant A only sees its own records.\n")

        # --------------------------------------------------
        # 7. Search as Tenant B
        # --------------------------------------------------

        results_b = milvus.search_chunks(
            collection_name=COLLECTION,
            query_embedding=query_embedding,
            tenant_id=tenant_b,
            index_type="HNSW",
            limit=TOP_K,
            embedding_dimension=EMBEDDING_DIMENSION,
        )

        print("Test 2: Tenant B Search")
        print(f"Results: {len(results_b)}")

        if len(results_b) != 2:
            raise AssertionError(
                f"Tenant B expected 2 results, got {len(results_b)}"
            )

        for result in results_b:

            entity = result.get("entity", result)

            if entity.get("tenant_id") != tenant_b:
                raise AssertionError(
                    "Tenant B accessed another tenant's data!"
                )

        print("PASSED: Tenant B only sees its own records.\n")

        # --------------------------------------------------
        # 8. Search using an unknown tenant
        # --------------------------------------------------

        unknown_tenant = str(uuid.uuid4())

        unknown_results = milvus.search_chunks(
            collection_name=COLLECTION,
            query_embedding=query_embedding,
            tenant_id=unknown_tenant,
            index_type="HNSW",
            limit=TOP_K,
            embedding_dimension=EMBEDDING_DIMENSION,
        )

        print("Test 3: Unknown Tenant Search")
        print(f"Results: {len(unknown_results)}")

        if unknown_results:
            raise AssertionError(
                "Unknown tenant received records!"
            )

        print("PASSED: Unknown tenant receives no records.\n")

        # --------------------------------------------------
        # 9. Final result
        # --------------------------------------------------

        print("=" * 50)
        print("ALL MULTI-TENANT ISOLATION TESTS PASSED!")
        print("=" * 50)

    finally:
        # Remove only the temporary test collection.
        try:
            if milvus.has_collection(COLLECTION):
                client.drop_collection(collection_name=COLLECTION)
                print("\nTemporary test collection removed.")
        finally:
            milvus.close()


if __name__ == "__main__":
    main()
