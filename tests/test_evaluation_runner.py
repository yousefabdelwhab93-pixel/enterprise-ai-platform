
from uuid import uuid4
from unittest.mock import MagicMock

import pytest

from backend.app.services.evaluation.dataset import EvaluationSample
from backend.app.services.evaluation.evaluation_runner import EvaluationRunner


@pytest.fixture
def setup_runner():
    reranking_service = MagicMock()
    evaluator = MagicMock()

    runner = EvaluationRunner(
        reranking_service=reranking_service,
        evaluator=evaluator,
    )

    return runner, reranking_service, evaluator


def test_run_evaluates_all_samples(setup_runner):
    runner, reranking_service, evaluator = setup_runner

    dataset = [
        EvaluationSample(
            question="Question 1",
            relevant_chunk_ids=["chunk-1"],
        ),
        EvaluationSample(
            question="Question 2",
            relevant_chunk_ids=["chunk-2"],
        ),
    ]

    reranking_service.search_with_intermediate_results.return_value = {
        "hybrid_results": [],
        "reranked_results": [],
    }

    evaluator.evaluate_sample.side_effect = [
        {
            "question": "Question 1",
            "hybrid_retrieval": {
                "recall@5": 0.5,
                "mrr@10": 0.5,
                "ndcg@10": 0.5,
            },
            "reranking": {
                "recall@5": 1.0,
                "mrr@10": 1.0,
                "ndcg@10": 1.0,
            },
        },
        {
            "question": "Question 2",
            "hybrid_retrieval": {
                "recall@5": 1.0,
                "mrr@10": 1.0,
                "ndcg@10": 1.0,
            },
            "reranking": {
                "recall@5": 1.0,
                "mrr@10": 1.0,
                "ndcg@10": 1.0,
            },
        },
    ]

    result = runner.run(
        dataset=dataset,
        tenant_id=uuid4(),
    )

    assert result["total_questions"] == 2
    assert len(result["results"]) == 2

    assert result["summary"]["hybrid_retrieval"]["recall@5"] == 0.75
    assert result["summary"]["reranking"]["recall@5"] == 1.0

    assert reranking_service.search_with_intermediate_results.call_count == 2


def test_run_rejects_empty_dataset(setup_runner):
    runner, _, _ = setup_runner

    with pytest.raises(ValueError):
        runner.run(
            dataset=[],
            tenant_id=uuid4(),
        )
