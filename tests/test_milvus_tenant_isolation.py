
import json
import uuid
from pathlib import Path

from backend.app.integrations.vector_db.milvus import MilvusDBClient


COLLECTION = "benchmark_v2_10000_hnsw"
QUERY_CACHE = Path("tests/artifacts/benchmark_query_embeddings.json")

TOP_K = 5
EMBEDDING_DIMENSION = 1024


def main():

    milvus = MilvusDBClient()

    try:
        client = milvus.connect()

        # Get an existing tenant ID from the collection
        tenant_rows = client.query(
            collection_name=COLLECTION,
            filter="chunk_index >= 0",
            output_fields=["tenant_id"],
            limit=1,
        )

        if not tenant_rows:
            raise RuntimeError("No benchmark tenant found.")

        valid_tenant_id = tenant_rows[0]["tenant_id"]

        # Generate a tenant ID that does not exist
        invalid_tenant_id = str(uuid.uuid4())

        # Load a cached query embedding
        if not QUERY_CACHE.exists():
            raise FileNotFoundError(
                f"Query cache not found: {QUERY_CACHE}"
            )

        with QUERY_CACHE.open("r", encoding="utf-8") as file:
            cached_embeddings = json.load(file)

        query = "How does retrieval augmented generation work?"

        if query not in cached_embeddings:
            raise KeyError("Query embedding not found in cache.")

        query_embedding = cached_embeddings[query]

        if len(query_embedding) != EMBEDDING_DIMENSION:
            raise ValueError("Unexpected embedding dimension.")

        print("Starting Tenant Isolation Test...\n")

        # Test 1: Existing tenant
        valid_results = milvus.search_chunks(
            collection_name=COLLECTION,
            query_embedding=query_embedding,
            tenant_id=valid_tenant_id,
            index_type="HNSW",
            limit=TOP_K,
            embedding_dimension=EMBEDDING_DIMENSION,
        )

        print("Test 1: Existing Tenant")
        print(f"Tenant ID: {valid_tenant_id}")
        print(f"Results: {len(valid_results)}")

        if not valid_results:
            raise AssertionError(
                "Existing tenant returned no results."
            )

        for result in valid_results:

            entity = result.get("entity", result)
            returned_tenant = entity.get("tenant_id")

            if returned_tenant != valid_tenant_id:
                raise AssertionError(
                    "Tenant isolation violation detected!"
                )

        print("Status: PASSED\n")

        # Test 2: Non-existing tenant
        invalid_results = milvus.search_chunks(
            collection_name=COLLECTION,
            query_embedding=query_embedding,
            tenant_id=invalid_tenant_id,
            index_type="HNSW",
            limit=TOP_K,
            embedding_dimension=EMBEDDING_DIMENSION,
        )

        print("Test 2: Non-existing Tenant")
        print(f"Tenant ID: {invalid_tenant_id}")
        print(f"Results: {len(invalid_results)}")

        if invalid_results:
            raise AssertionError(
                "Non-existing tenant received results!"
            )

        print("Status: PASSED\n")

        print("Tenant Isolation Tests Completed Successfully!")

    finally:
        milvus.close()


if __name__ == "__main__":
    main()
