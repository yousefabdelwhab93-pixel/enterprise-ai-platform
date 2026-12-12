import csv
import json
import os
import time
from pathlib import Path
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import settings
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient
from backend.app.integrations.vector_db.milvus import MilvusDBClient
from backend.app.integrations.reranking.jina import JinaRerankerClient

from backend.app.services.retrieval.dense_retrieval import DenseRetrievalService
from backend.app.services.retrieval.bm25_retrieval import BM25RetrievalService
from backend.app.services.retrieval.hybrid_retrieval import HybridRetrievalService
from backend.app.services.retrieval.reranking import RerankingService

from tests.evaluation.metrics import evaluate_run


BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "results"

K = 5
CANDIDATE_LIMIT = 20


def load_dataset():
    with open(BASE_DIR / "queries.json", encoding="utf-8") as file:
        queries = json.load(file)

    with open(BASE_DIR / "qrels.json", encoding="utf-8") as file:
        qrels = json.load(file)

    if set(queries) != set(qrels):
        raise ValueError("Query IDs and Qrels IDs do not match.")

    return queries, qrels


def get_tenant_id(db):
    configured_id = os.getenv("EVALUATION_TENANT_ID")

    if configured_id:
        return UUID(configured_id)

    tenant_ids = db.execute(
        text("SELECT DISTINCT tenant_id FROM document_chunks")
    ).scalars().all()

    if len(tenant_ids) != 1:
        raise RuntimeError(
            "Expected exactly one tenant in evaluation data. "
            "Set EVALUATION_TENANT_ID explicitly."
        )

    return UUID(str(tenant_ids[0]))


def main():
    database_url = os.getenv("EVALUATION_DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "EVALUATION_DATABASE_URL is required. "
            "The evaluation must use the ParadeDB test database."
        )

    queries, qrels = load_dataset()

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
    )

    Session = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    milvus_client = MilvusDBClient()

    try:
        with Session() as db:
            tenant_id = get_tenant_id(db)

            print(f"Evaluation tenant: {tenant_id}")
            print(f"Queries: {len(queries)}")

            embedding_client = JinaEmbeddingClient(
                api_key=settings.JINA_API_KEY,
                model=settings.JINA_EMBEDDING_MODEL,
            )

            reranker_client = JinaRerankerClient(
                api_key=settings.JINA_API_KEY,
                model=settings.JINA_RERANKER_MODEL,
            )

            dense = DenseRetrievalService(
                db=db,
                embedding_client=embedding_client,
                milvus_client=milvus_client,
            )

            bm25 = BM25RetrievalService(db=db)

            hybrid = HybridRetrievalService(
                dense_retrieval=dense,
                bm25_retrieval=bm25,
                rrf_k=60,
            )

            reranking = RerankingService(
                hybrid_retrieval=hybrid,
                reranker=reranker_client,
            )

            methods = {
                "dense": lambda query: dense.search(
                    query, tenant_id, K
                ),
                "bm25": lambda query: bm25.search(
                    query, tenant_id, K
                ),
                "hybrid": lambda query: hybrid.search(
                    query, tenant_id, K, CANDIDATE_LIMIT
                ),
                "reranked": lambda query: reranking.search(
                    query, tenant_id, K, CANDIDATE_LIMIT
                ),
            }

            all_results = {}

            for method_name, search_function in methods.items():
                print(f"\nRunning {method_name} retrieval...")

                run = {}
                latencies = {}

                for query_id, query in queries.items():
                    start = time.perf_counter()

                    results = search_function(query)

                    elapsed = time.perf_counter() - start

                    chunk_ids = [
                        str(item["chunk"].id)
                        for item in results
                    ]

                    run[query_id] = chunk_ids
                    latencies[query_id] = round(elapsed, 4)

                    print(
                        f"  {query_id}: {len(chunk_ids)} results "
                        f"in {elapsed:.3f}s"
                    )

                metrics = evaluate_run(
                    run=run,
                    all_qrels=qrels,
                    k=K,
                )

                all_results[method_name] = {
                    "metrics": metrics,
                    "mean_latency_seconds": (
                        sum(latencies.values()) / len(latencies)
                    ),
                    "latencies": latencies,
                    "run": run,
                }

                print("  Metrics:", metrics["averages"])

            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

            with open(
                OUTPUT_DIR / "evaluation_results.json",
                "w",
                encoding="utf-8",
            ) as file:
                json.dump(
                    all_results,
                    file,
                    indent=2,
                    ensure_ascii=False,
                )

            with open(
                OUTPUT_DIR / "evaluation_summary.csv",
                "w",
                newline="",
                encoding="utf-8",
            ) as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "method",
                        "recall@5",
                        "mrr@5",
                        "ndcg@5",
                        "mean_latency_seconds",
                    ],
                )

                writer.writeheader()

                for method, result in all_results.items():
                    writer.writerow({
                        "method": method,
                        **result["metrics"]["averages"],
                        "mean_latency_seconds": (
                            result["mean_latency_seconds"]
                        ),
                    })

            print("\nEvaluation completed.")
            print(f"Results saved in: {OUTPUT_DIR}")

            print("\nFinal comparison:")
            for method, result in all_results.items():
                print(
                    f"{method:12} "
                    f"Recall={result['metrics']['averages']['recall@5']:.4f} "
                    f"MRR={result['metrics']['averages']['mrr@5']:.4f} "
                    f"NDCG={result['metrics']['averages']['ndcg@5']:.4f} "
                    f"Latency={result['mean_latency_seconds']:.3f}s"
                )

    finally:
        milvus_client.close()
        engine.dispose()


if __name__ == "__main__":
    main()
