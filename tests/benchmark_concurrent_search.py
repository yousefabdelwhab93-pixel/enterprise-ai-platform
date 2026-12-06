
import json
import time
import threading

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

from backend.app.integrations.vector_db.milvus import MilvusDBClient


# ================= CONFIGURATION =================

COLLECTION = "benchmark_v2_10000_hnsw"

QUERY_CACHE = Path(
    "tests/artifacts/benchmark_query_embeddings.json"
)

OUTPUT_PATH = Path(
    "tests/artifacts/stress_test_results.json"
)

TOP_K = 5
EMBEDDING_DIMENSION = 1024

CONCURRENT_USERS = [10, 20, 50]

REQUESTS_PER_USER = 200
WARMUP_REQUESTS = 20


QUERIES = [
    "What are intelligent agents and AI applications?",
    "What is supervised learning and classification?",
    "How do neural networks and backpropagation work?",
    "Explain text tokenization and sentiment analysis.",
    "How does object detection and image segmentation work?",
    "Explain HNSW indexing and vector similarity search.",
    "How does retrieval augmented generation work?",
    "Explain cloud infrastructure and load balancing.",
    "How do encryption and intrusion detection work?",
    "Explain software architecture and unit testing.",
]


# ================= LOAD EMBEDDINGS =================

def load_query_embeddings():

    if not QUERY_CACHE.exists():
        raise FileNotFoundError(
            f"Query cache not found: {QUERY_CACHE}"
        )

    with QUERY_CACHE.open("r", encoding="utf-8") as file:
        cached = json.load(file)

    embeddings = []

    for query in QUERIES:

        if query not in cached:
            raise KeyError(
                f"Missing query embedding: {query}"
            )

        embedding = cached[query]

        if len(embedding) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Invalid embedding dimension: {query}"
            )

        embeddings.append(embedding)

    return embeddings


# ================= SEARCH =================

def run_search(milvus, query_embedding, tenant_id):

    return milvus.search_chunks(
        collection_name=COLLECTION,
        query_embedding=query_embedding,
        tenant_id=tenant_id,
        index_type="HNSW",
        limit=TOP_K,
        embedding_dimension=EMBEDDING_DIMENSION,
    )


# ================= SIMULATE USER =================

def simulate_user(
    user_id,
    request_count,
    barrier,
    milvus,
    embeddings,
    tenant_id,
):

    latencies = []
    successful_requests = 0
    empty_results = 0
    errors = 0
    error_samples = []

    # Start all users together.
    barrier.wait()

    for request_number in range(request_count):

        query_index = (
            user_id * request_count + request_number
        ) % len(embeddings)

        query_embedding = embeddings[query_index]

        start = time.perf_counter()

        try:

            results = run_search(
                milvus,
                query_embedding,
                tenant_id,
            )

            elapsed_ms = (
                time.perf_counter() - start
            ) * 1000

            latencies.append(elapsed_ms)

            if results:
                successful_requests += 1
            else:
                empty_results += 1

        except Exception as exc:

            errors += 1

            if len(error_samples) < 5:
                error_samples.append(str(exc))

    return {
        "latencies": latencies,
        "successful_requests": successful_requests,
        "empty_results": empty_results,
        "errors": errors,
        "error_samples": error_samples,
    }


# ================= STRESS TEST =================

def benchmark_concurrency(
    milvus,
    embeddings,
    tenant_id,
    concurrent_users,
):

    total_requests = (
        concurrent_users * REQUESTS_PER_USER
    )

    barrier = threading.Barrier(concurrent_users)

    all_latencies = []

    successful_requests = 0
    empty_results = 0
    total_errors = 0
    error_samples = []

    print("\n" + "=" * 55)
    print(f"Testing {concurrent_users} concurrent users")
    print(f"Total requests: {total_requests}")
    print("=" * 55)

    start_time = time.perf_counter()

    with ThreadPoolExecutor(
        max_workers=concurrent_users
    ) as executor:

        futures = []

        for user_id in range(concurrent_users):

            future = executor.submit(
                simulate_user,
                user_id,
                REQUESTS_PER_USER,
                barrier,
                milvus,
                embeddings,
                tenant_id,
            )

            futures.append(future)

        for future in as_completed(futures):

            result = future.result()

            all_latencies.extend(result["latencies"])

            successful_requests += (
                result["successful_requests"]
            )

            empty_results += result["empty_results"]
            total_errors += result["errors"]

            error_samples.extend(
                result["error_samples"]
            )

    total_time = time.perf_counter() - start_time

    completed_requests = (
        successful_requests + empty_results
    )

    failed_requests = empty_results + total_errors

    error_rate = (
        failed_requests / total_requests
    ) * 100

    qps = (
        successful_requests / total_time
        if total_time > 0
        else 0
    )

    if all_latencies:

        values = np.array(all_latencies)

        avg_latency = float(values.mean())
        p95_latency = float(np.percentile(values, 95))
        p99_latency = float(np.percentile(values, 99))
        max_latency = float(values.max())

    else:

        avg_latency = 0
        p95_latency = 0
        p99_latency = 0
        max_latency = 0

    return {
        "users": concurrent_users,
        "requests_per_user": REQUESTS_PER_USER,
        "total_requests": total_requests,
        "successful_requests": successful_requests,
        "empty_results": empty_results,
        "exceptions": total_errors,
        "failed_requests": failed_requests,
        "completed_requests": completed_requests,
        "error_rate": error_rate,
        "total_time": total_time,
        "avg_latency": avg_latency,
        "p95_latency": p95_latency,
        "p99_latency": p99_latency,
        "max_latency": max_latency,
        "qps": qps,
        "error_samples": error_samples[:5],
    }


# ================= MAIN =================

def main():

    milvus = MilvusDBClient()

    try:

        client = milvus.connect()

        print("\nStarting Milvus Stress Test...")

        print(f"Collection: {COLLECTION}")

        # Get benchmark tenant.
        tenant_rows = client.query(
            collection_name=COLLECTION,
            filter="chunk_index >= 0",
            output_fields=["tenant_id"],
            limit=1,
        )

        if not tenant_rows:
            raise RuntimeError(
                "No benchmark tenant found."
            )

        tenant_id = tenant_rows[0]["tenant_id"]

        print(f"Tenant ID: {tenant_id}")

        # Load cached embeddings.
        embeddings = load_query_embeddings()

        print("Cached query embeddings loaded.")

        # Load collection.
        milvus.load_collection(COLLECTION)

        # Warm-up.
        print("\nRunning warm-up...")

        for index in range(WARMUP_REQUESTS):

            run_search(
                milvus,
                embeddings[index % len(embeddings)],
                tenant_id,
            )

        print("Warm-up completed.")

        results = []

        # Run staged stress tests.
        for users in CONCURRENT_USERS:

            result = benchmark_concurrency(
                milvus,
                embeddings,
                tenant_id,
                users,
            )

            results.append(result)

            print("\nStage completed.")
            print(f"Users: {result['users']}")
            print(f"Successful: {result['successful_requests']}")
            print(f"Empty results: {result['empty_results']}")
            print(f"Exceptions: {result['exceptions']}")
            print(f"Error rate: {result['error_rate']:.2f}%")
            print(f"Average latency: {result['avg_latency']:.3f} ms")
            print(f"P95 latency: {result['p95_latency']:.3f} ms")
            print(f"P99 latency: {result['p99_latency']:.3f} ms")
            print(f"Max latency: {result['max_latency']:.3f} ms")
            print(f"Throughput: {result['qps']:.2f} requests/sec")
            print(f"Duration: {result['total_time']:.3f} seconds")

            if result["error_rate"] >= 5:
                print(
                    "\nWARNING: Error rate reached 5%. "
                    "Stopping further stress stages."
                )
                break

    finally:
        milvus.close()

    # Save results.
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=4)

    print("\n" + "=" * 55)
    print("STRESS TEST COMPLETED")
    print("=" * 55)

    print(f"Results saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
