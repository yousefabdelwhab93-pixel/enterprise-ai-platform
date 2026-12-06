
from backend.app.integrations.vector_db.milvus import MilvusDBClient
import time


COLLECTIONS = [
    "benchmark_v2_10000_flat",
    "benchmark_v2_10000_hnsw",
    "benchmark_v2_10000_ivf_flat",
]

EXPECTED_COUNT = 10000


def main():
    db = MilvusDBClient()

    try:
        client = db.connect()

        print("Verifying Milvus collections...\n")

        all_verified = True

        for collection_name in COLLECTIONS:

            print(f"Checking collection: {collection_name}")

            if not db.has_collection(collection_name):
                print("ERROR: Collection not found!\n")
                all_verified = False
                continue

            # Load collection into memory
            db.load_collection(collection_name)

            # Flush pending data to persistent storage
            print("Flushing collection...")
            client.flush(collection_name=collection_name)

            # Give Milvus time to update statistics
            time.sleep(3)

            # Get collection statistics
            stats = client.get_collection_stats(
                collection_name=collection_name
            )

            actual_count = int(stats["row_count"])

            print(f"Expected count: {EXPECTED_COUNT}")
            print(f"Actual count:   {actual_count}")

            if actual_count == EXPECTED_COUNT:
                print("Status: OK\n")
            else:
                print("Status: COUNT MISMATCH\n")
                all_verified = False

        if all_verified:
            print("All collections verified successfully!")
        else:
            print("Some collections have incorrect counts.")
            print("Do not run the insertion script again yet.")

    finally:
        db.close()


if __name__ == "__main__":
    main()
