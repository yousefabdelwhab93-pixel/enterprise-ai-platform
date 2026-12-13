
import pytest

from backend.app.services.evaluation.retrieval_metrics import (
    recall_at_k,
    mrr_at_k,
    ndcg_at_k,
    evaluate_retrieval,
)


def test_recall_at_k():
    retrieved = ["A", "B", "C", "D"]
    relevant = {"B", "D"}

    assert recall_at_k(retrieved, relevant, k=3) == 0.5


def test_mrr_at_k():
    retrieved = ["A", "B", "C"]
    relevant = {"B", "C"}

    assert mrr_at_k(retrieved, relevant, k=3) == 0.5


def test_ndcg_at_k():
    retrieved = ["B", "A", "C"]
    relevance = {
        "A": 3,
        "B": 2,
        "C": 1,
    }

    score = ndcg_at_k(retrieved, relevance, k=3)

    assert 0 < score < 1


def test_recall_with_no_relevant_items():
    assert recall_at_k(["A", "B"], set(), k=2) == 0.0


def test_mrr_with_no_relevant_results():
    assert mrr_at_k(["A", "B"], {"C"}, k=2) == 0.0


def test_evaluate_retrieval():
    retrieved = ["A", "B", "C"]
    relevant = {"B", "C"}
    relevance = {"A": 0, "B": 2, "C": 1}

    results = evaluate_retrieval(
        retrieved_ids=retrieved,
        relevant_ids=relevant,
        relevance_scores=relevance,
    )

    assert results["recall@5"] == 1.0
    assert results["mrr@10"] == 0.5
    assert "ndcg@10" in results


def test_invalid_k():
    with pytest.raises(ValueError):
        recall_at_k(["A"], {"A"}, k=0)
