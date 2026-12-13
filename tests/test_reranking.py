
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import Mock

import pytest

from backend.app.services.retrieval.reranking import RerankingService


@pytest.fixture
def setup_service():
    hybrid = Mock()
    reranker = Mock()

    service = RerankingService(
        hybrid_retrieval=hybrid,
        reranker=reranker,
    )

    tenant_id = uuid4()

    hybrid_results = [
        {
            "chunk": SimpleNamespace(
                id="chunk-1",
                content="First document",
            ),
            "score": 0.03,
            "rank": 1,
        },
        {
            "chunk": SimpleNamespace(
                id="chunk-2",
                content="Second document",
            ),
            "score": 0.02,
            "rank": 2,
        },
    ]

    hybrid.search.return_value = hybrid_results

    reranker.rerank.return_value = [
        {"index": 1, "relevance_score": 0.95},
        {"index": 0, "relevance_score": 0.70},
    ]

    return service, hybrid, reranker, tenant_id


def test_search_with_intermediate_results(setup_service):
    service, hybrid, reranker, tenant_id = setup_service

    results = service.search_with_intermediate_results(
        query="Test question",
        tenant_id=tenant_id,
        limit=2,
        candidate_limit=2,
    )

    assert len(results["hybrid_results"]) == 2
    assert len(results["reranked_results"]) == 2

    assert results["hybrid_results"][0]["chunk"].id == "chunk-1"

    assert results["reranked_results"][0]["chunk"].id == "chunk-2"
    assert results["reranked_results"][0]["rank"] == 1
    assert results["reranked_results"][0]["rerank_score"] == 0.95

    reranker.rerank.assert_called_once()


def test_search_backward_compatibility(setup_service):
    service, hybrid, reranker, tenant_id = setup_service

    results = service.search(
        query="Test question",
        tenant_id=tenant_id,
        limit=2,
        candidate_limit=2,
    )

    assert len(results) == 2
    assert results[0]["chunk"].id == "chunk-2"
    assert results[0]["rank"] == 1


def test_empty_hybrid_results(setup_service):
    service, hybrid, reranker, tenant_id = setup_service

    hybrid.search.return_value = []

    results = service.search_with_intermediate_results(
        query="Test question",
        tenant_id=tenant_id,
        limit=2,
        candidate_limit=2,
    )

    assert results["hybrid_results"] == []
    assert results["reranked_results"] == []

    reranker.rerank.assert_not_called()


def test_invalid_candidate_limit(setup_service):
    service, hybrid, reranker, tenant_id = setup_service

    with pytest.raises(ValueError):
        service.search(
            query="Test question",
            tenant_id=tenant_id,
            limit=5,
            candidate_limit=3,
        )
