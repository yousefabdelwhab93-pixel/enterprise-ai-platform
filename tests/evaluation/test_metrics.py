import pytest

from tests.evaluation.metrics import (
    recall_at_k,
    mrr_at_k,
    ndcg_at_k,
    evaluate_run,
)


@pytest.fixture
def qrels():
    return {
        "chunk-A": 3,
        "chunk-B": 2,
        "chunk-C": 1,
    }


def test_recall_at_k(qrels):
    results = ["chunk-A", "chunk-X", "chunk-B"]

    assert recall_at_k(results, qrels, 3) == 1.0


def test_mrr_at_k(qrels):
    results = ["chunk-X", "chunk-B", "chunk-A"]

    assert mrr_at_k(results, qrels, 3) == 0.5


def test_ndcg_at_k(qrels):
    results = ["chunk-A", "chunk-B", "chunk-C"]

    assert ndcg_at_k(results, qrels, 3) == pytest.approx(1.0)


def test_empty_results(qrels):
    assert recall_at_k([], qrels, 5) == 0.0
    assert mrr_at_k([], qrels, 5) == 0.0
    assert ndcg_at_k([], qrels, 5) == 0.0


def test_evaluate_run(qrels):
    run = {
    "Q01": ["chunk-A", "chunk-B", "chunk-C"]
}

    result = evaluate_run(run, {"Q01": qrels}, k=3)

    assert result["queries_evaluated"] == 1
    assert result["averages"]["recall@3"] == 1.0
    assert result["averages"]["mrr@3"] == 1.0
    assert result["averages"]["ndcg@3"] == pytest.approx(1.0)


def test_invalid_k(qrels):
    with pytest.raises(ValueError):
        recall_at_k([], qrels, 0)
