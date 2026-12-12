import math


def _validate_k(k: int) -> None:
    if not isinstance(k, int) or isinstance(k, bool) or k <= 0:
        raise ValueError("k must be a positive integer")


def recall_at_k(retrieved_ids, qrels, k):
    _validate_k(k)

    relevant = {
        chunk_id for chunk_id, grade in qrels.items()
        if grade >= 2
    }

    if not relevant:
        return 0.0

    retrieved = set(retrieved_ids[:k])
    return len(retrieved & relevant) / len(relevant)


def mrr_at_k(retrieved_ids, qrels, k):
    _validate_k(k)

    for rank, chunk_id in enumerate(retrieved_ids[:k], start=1):
        if qrels.get(chunk_id, 0) >= 2:
            return 1.0 / rank

    return 0.0


def _dcg(grades):
    return sum(
        (2 ** grade - 1) / math.log2(rank + 1)
        for rank, grade in enumerate(grades, start=1)
    )


def ndcg_at_k(retrieved_ids, qrels, k):
    _validate_k(k)

    actual = [
        qrels.get(chunk_id, 0)
        for chunk_id in retrieved_ids[:k]
    ]

    ideal = sorted(qrels.values(), reverse=True)[:k]

    ideal_dcg = _dcg(ideal)

    if ideal_dcg == 0:
        return 0.0

    return _dcg(actual) / ideal_dcg


def evaluate_query(retrieved_ids, qrels, k=5):
    return {
        f"recall@{k}": recall_at_k(retrieved_ids, qrels, k),
        f"mrr@{k}": mrr_at_k(retrieved_ids, qrels, k),
        f"ndcg@{k}": ndcg_at_k(retrieved_ids, qrels, k),
    }


def evaluate_run(run, all_qrels, k=5):
    _validate_k(k)

    if not all_qrels:
        raise ValueError("Ground-truth dataset cannot be empty")

    per_query = {
        query_id: evaluate_query(
            run.get(query_id, []), qrels, k
        )
        for query_id, qrels in all_qrels.items()
    }

    metric_names = [
        f"recall@{k}",
        f"mrr@{k}",
        f"ndcg@{k}",
    ]

    averages = {
        metric: sum(
            result[metric] for result in per_query.values()
        ) / len(per_query)
        for metric in metric_names
    }

    return {
        "k": k,
        "queries_evaluated": len(per_query),
        "per_query": per_query,
        "averages": averages,
    }
