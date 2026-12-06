
import json
import time
from pathlib import Path

import numpy as np

from backend.app.core.config import settings
from backend.app.integrations.vector_db.milvus import MilvusDBClient
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient


# V2 collections: 10,000 vectors per collection
COLLECTIONS = {
    "FLAT": "benchmark_v2_10000_flat",
    "HNSW": "benchmark_v2_10000_hnsw",
    "IVF_FLAT": "benchmark_v2_10000_ivf_flat",
}


QUERIES = [
    ("artificial_intelligence", "What are intelligent agents and AI applications?"),
    ("machine_learning", "What is supervised learning and classification?"),
    ("deep_learning", "How do neural networks and backpropagation work?"),
    ("nlp", "Explain text tokenization and sentiment analysis."),
    ("computer_vision", "How does object detection and image segmentation work?"),
    ("vector_databases", "Explain HNSW indexing and vector similarity search."),
    ("rag_systems", "How does retrieval augmented generation work?"),
    ("cloud_computing", "Explain cloud infrastructure and load balancing."),
    ("cybersecurity", "How do encryption and intrusion detection work?"),
    ("software_engineering", "Explain software architecture and unit testing."),
]


TOP_K = 5
WARMUP_ROUNDS = 2
BENCHMARK_ROUNDS = 20
EMBEDDING_DIMENSION = 1024

# Reuse the same query embeddings cache from V1.
# This ensures a fair comparison between V1 and V2.
QUERY_CACHE = Path(
    "tests/artifacts/benchmark_query_embeddings.json"
)


def load_query_embeddings(jina):

    if QUERY_CACHE.exists():

        with QUERY_CACHE.open("r", encoding="utf-8") as file:
            cached = json.load(file)

        if all(query in cached for _, query in QUERIES):

            print("Query embeddings loaded from cache.")

            return cached

    QUERY_CACHE.parent.mkdir(parents=True, exist_ok=True)

    embeddings = {}

    print("Generating query embeddings...")

    for topic_id, query in QUERIES:

        embedding = jina.embed_query(query)

        if len(embedding) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Unexpected embedding dimension for: {query}"
            )

        embeddings[query] = embedding

    with QUERY_CACHE.open("w", encoding="utf-8") as file:
        json.dump(embeddings, file)

    print("Query embeddings generated and cached.")

    return embeddings


def extract_ids(results):

    ids = []

    for hit in results:

        entity = hit.get("entity", hit)

        chunk_id = entity.get("chunk_id", hit.get("id"))

        if chunk_id is not None:
            ids.append(str(chunk_id))

    return ids


def extract_topics(results):

    topics = []

    for hit in results:

        entity = hit.get("entity", hit)

        topics.append(entity.get("section_number"))

    return topics


def search(
    milvus,
    collection,
    query_embedding,
    tenant_id,
    index_type,
):

    return milvus.search_chunks(
        collection_name=collection,
        query_embedding=query_embedding,
        tenant_id=tenant_id,
        index_type=index_type,
        limit=TOP_K,
        embedding_dimension=EMBEDDING_DIMENSION,
    )


def main():

    milvus = MilvusDBClient()

    jina = JinaEmbeddingClient(
        api_key=settings.JINA_API_KEY,
        model=settings.JINA_EMBEDDING_MODEL,
    )

    try:

        raw_client = milvus.connect()

        # Get the benchmark tenant ID from the FLAT collection.
        tenant_rows = raw_client.query(
            collection_name=COLLECTIONS["FLAT"],
            filter="chunk_index >= 0",
            output_fields=["tenant_id"],
            limit=1,
        )

        if not tenant_rows:
            raise RuntimeError(
                "No benchmark tenant found in FLAT collection."
            )

        tenant_id = tenant_rows[0]["tenant_id"]

        print(f"Benchmark tenant ID: {tenant_id}")

        # Load cached query embeddings.
        query_embeddings = load_query_embeddings(jina)

        # Make sure all collections are loaded.
        print("\nLoading collections...")

        for index_type, collection in COLLECTIONS.items():

            if not milvus.has_collection(collection):
                raise RuntimeError(
                    f"Collection not found: {collection}"
                )

            milvus.load_collection(collection)

            print(f"{index_type}: Loaded successfully")

        # Warm up each index before measuring.
        print("\nRunning warm-up...")

        for index_type, collection in COLLECTIONS.items():

            for _ in range(WARMUP_ROUNDS):

                for _, query in QUERIES:

                    search(
                        milvus,
                        collection,
                        query_embeddings[query],
                        tenant_id,
                        index_type,
                    )

        print("Warm-up completed.")

        timings = {
            name: [] for name in COLLECTIONS
        }

        results_by_index = {
            name: {} for name in COLLECTIONS
        }

        # Run the actual benchmark.
        for index_type, collection in COLLECTIONS.items():

            print(f"\nBenchmarking {index_type}...")

            for topic_id, query in QUERIES:

                query_embedding = query_embeddings[query]

                latest_results = []

                for _ in range(BENCHMARK_ROUNDS):

                    start = time.perf_counter()

                    results = search(
                        milvus,
                        collection,
                        query_embedding,
                        tenant_id,
                        index_type,
                    )

                    elapsed_ms = (
                        time.perf_counter() - start
                    ) * 1000

                    timings[index_type].append(elapsed_ms)

                    latest_results = results

                results_by_index[index_type][query] = {
                    "ids": extract_ids(latest_results),
                    "topics": extract_topics(latest_results),
                    "expected_topic": topic_id,
                }

            print(f"{index_type}: Completed")

        # Calculate latency and throughput.
        print("\n========== PERFORMANCE RESULTS ==========")

        for index_type in COLLECTIONS:

            values = np.array(timings[index_type])

            total_seconds = values.sum() / 1000

            qps = len(values) / total_seconds

            print(f"\n{index_type}")

            print(
                f"Average Latency: {values.mean():.3f} ms"
            )

            print(
                f"P95 Latency: {np.percentile(values, 95):.3f} ms"
            )

            print(
                f"QPS: {qps:.2f}"
            )

        # FLAT is the exact-search reference.
        print("\n========== ACCURACY RESULTS ==========")

        for index_type in COLLECTIONS:

            recalls = []
            precisions = []

            for _, query in QUERIES:

                actual = results_by_index[index_type][query]

                reference = results_by_index["FLAT"][query]

                reference_ids = set(reference["ids"])
                actual_ids = set(actual["ids"])

                if reference_ids:

                    recall = (
                        len(reference_ids & actual_ids)
                        / len(reference_ids)
                    )

                    recalls.append(recall)

                if actual["topics"]:

                    precision = (
                        sum(
                            topic == actual["expected_topic"]
                            for topic in actual["topics"]
                        )
                        / len(actual["topics"])
                    )

                    precisions.append(precision)

            print(f"\n{index_type}")

            if recalls:
                print(
                    f"Average Recall@{TOP_K}: "
                    f"{np.mean(recalls) * 100:.2f}%"
                )

            if precisions:
                print(
                    f"Average Topic Precision@{TOP_K}: "
                    f"{np.mean(precisions) * 100:.2f}%"
                )

        print("\nBenchmark Completed Successfully!")

    finally:
        milvus.close()


if __name__ == "__main__":
    main()
