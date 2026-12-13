
from math import log2


def recall_at_k(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: int = 5,
) -> float:
    """Calculate the fraction of relevant items retrieved in top K."""

    if k <= 0:
        raise ValueError("k must be greater than zero")

    if not relevant_ids:
        return 0.0

    retrieved_top_k = retrieved_ids[:k]
    relevant_retrieved = set(retrieved_top_k) & relevant_ids

    return len(relevant_retrieved) / len(relevant_ids)


def mrr_at_k(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: int = 10,
) -> float:
    """Calculate the reciprocal rank of the first relevant result."""

    if k <= 0:
        raise ValueError("k must be greater than zero")

    for rank, item_id in enumerate(retrieved_ids[:k], start=1):
        if item_id in relevant_ids:
            return 1.0 / rank

    return 0.0


def ndcg_at_k(
    retrieved_ids: list[str],
    relevance_scores: dict[str, int],
    k: int = 10,
) -> float:
    """Calculate NDCG@K using graded relevance scores."""

    if k <= 0:
        raise ValueError("k must be greater than zero")

    def dcg(items: list[str]) -> float:
        score = 0.0

        for rank, item_id in enumerate(items[:k], start=1):
            relevance = relevance_scores.get(item_id, 0)
            score += (2**relevance - 1) / log2(rank + 1)

        return score

    actual_dcg = dcg(retrieved_ids)

    ideal_ids = sorted(
        relevance_scores,
        key=lambda item: relevance_scores[item],
        reverse=True,
    )

    ideal_dcg = dcg(ideal_ids)

    if ideal_dcg == 0:
        return 0.0

    return actual_dcg / ideal_dcg


def evaluate_retrieval(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    relevance_scores: dict[str, int],
) -> dict[str, float]:
    """Calculate the main retrieval evaluation metrics."""

    return {
        "recall@5": recall_at_k(retrieved_ids, relevant_ids, k=5),
        "mrr@10": mrr_at_k(retrieved_ids, relevant_ids, k=10),
        "ndcg@10": ndcg_at_k(retrieved_ids, relevance_scores, k=10),
    }
