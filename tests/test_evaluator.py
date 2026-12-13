
from types import SimpleNamespace

import pytest

from backend.app.services.evaluation.dataset import EvaluationSample
from backend.app.services.evaluation.evaluator import RetrievalEvaluator


@pytest.fixture
def evaluator():
    return RetrievalEvaluator()


@pytest.fixture
def sample():
    return EvaluationSample(
        question="What is RAG?",
        reference_answer="Retrieval Augmented Generation.",
        relevant_chunk_ids=["chunk-1", "chunk-2"],
        relevance_scores={
            "chunk-1": 3,
            "chunk-2": 1,
        },
    )


def make_results(chunk_ids):
    return [
        {
            "chunk": SimpleNamespace(id=chunk_id),
            "rank": rank,
        }
        for rank, chunk_id in enumerate(chunk_ids, start=1)
    ]


def test_extract_chunk_ids(evaluator):
    results = make_results(["chunk-1", "chunk-2"])

    ids = evaluator.extract_chunk_ids(results)

    assert ids == ["chunk-1", "chunk-2"]


def test_evaluate_sample(evaluator, sample):
    hybrid_results = make_results(
        ["chunk-2", "chunk-1", "chunk-3"]
    )

    reranked_results = make_results(
        ["chunk-1", "chunk-2", "chunk-3"]
    )

    results = evaluator.evaluate_sample(
        sample=sample,
        hybrid_results=hybrid_results,
        reranked_results=reranked_results,
    )

    assert results["question"] == "What is RAG?"

    assert results["hybrid_retrieval"]["recall@5"] == 1.0
    assert results["reranking"]["recall@5"] == 1.0

    assert results["reranking"]["ndcg@10"] > (
        results["hybrid_retrieval"]["ndcg@10"]
    )


def test_empty_results(evaluator, sample):
    results = evaluator.evaluate_sample(
        sample=sample,
        hybrid_results=[],
        reranked_results=[],
    )

    assert results["hybrid_retrieval"]["recall@5"] == 0.0
    assert results["reranking"]["mrr@10"] == 0.0


def test_invalid_sample(evaluator):
    invalid_sample = EvaluationSample(
        question="",
        relevant_chunk_ids=[],
    )

    with pytest.raises(ValueError):
        evaluator.evaluate_sample(
            sample=invalid_sample,
            hybrid_results=[],
            reranked_results=[],
        )
