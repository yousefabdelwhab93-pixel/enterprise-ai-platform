from backend.app.integrations.vector_db.milvus import MilvusDBClient


def test_inspect_benchmark_collections():
    milvus = MilvusDBClient()

    collections = [
        "benchmark_flat",
        "benchmark_hnsw",
        "benchmark_ivf_flat",
    ]

    try:
        for name in collections:
            print(f"\n{'=' * 50}")
            print(f"Collection: {name}")

            description = milvus.describe_collection(name)

            print("Schema:")
            print(description)

            indexes = milvus.connect().list_indexes(
                collection_name=name
            )

            print("\nIndexes:")
            for index_name in indexes:
                index_info = milvus.connect().describe_index(
                    collection_name=name,
                    index_name=index_name,
                )
                print(index_info)

    finally:
        milvus.close()


if __name__ == "__main__":
    test_inspect_benchmark_collections()