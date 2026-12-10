
import uuid
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from backend.app.services.retrieval.dense_retrieval import (
    DenseRetrievalService,
)


@pytest.fixture
def retrieval_setup():
    tenant_id = uuid.uuid4()

    chunk_1_id = uuid.uuid4()
    chunk_2_id = uuid.uuid4()

    embedding_client = Mock()
    embedding_client.embed_query.return_value = [0.1] * 1024

    milvus_client = Mock()
    milvus_client.search_chunks.return_value = [
        {
            "id": str(chunk_2_id),
            "distance": 0.95,
            "entity": {"chunk_id": str(chunk_2_id)},
        },
        {
            "id": str(chunk_1_id),
            "distance": 0.90,
            "entity": {"chunk_id": str(chunk_1_id)},
        },
    ]

    db = Mock()

    service = DenseRetrievalService(
        db=db,
        embedding_client=embedding_client,
        milvus_client=milvus_client,
    )

    chunk_1 = SimpleNamespace(
        id=chunk_1_id,
        content="First chunk",
    )

    chunk_2 = SimpleNamespace(
        id=chunk_2_id,
        content="Second chunk",
    )

    service.chunk_repository.get_by_ids = Mock(
        return_value=[chunk_1, chunk_2]
    )

    return {
        "service": service,
        "tenant_id": tenant_id,
        "chunk_1": chunk_1,
        "chunk_2": chunk_2,
        "embedding_client": embedding_client,
        "milvus_client": milvus_client,
    }


def test_dense_retrieval_returns_ranked_chunks(retrieval_setup):
    data = retrieval_setup

    results = data["service"].search(
        query="How does load balancing work?",
        tenant_id=data["tenant_id"],
        limit=5,
    )

    assert len(results) == 2

    # Milvus ranking must be preserved.
    assert results[0]["chunk"] == data["chunk_2"]
    assert results[1]["chunk"] == data["chunk_1"]

    assert results[0]["rank"] == 1
    assert results[1]["rank"] == 2

    assert results[0]["distance"] == 0.95
    assert results[1]["distance"] == 0.90


def test_query_embedding_is_generated(retrieval_setup):
    data = retrieval_setup

    data["service"].search(
        query="What is load balancing?",
        tenant_id=data["tenant_id"],
    )

    data["embedding_client"].embed_query.assert_called_once_with(
        "What is load balancing?"
    )


def test_milvus_receives_correct_tenant(retrieval_setup):
    data = retrieval_setup

    data["service"].search(
        query="Explain smart grids",
        tenant_id=data["tenant_id"],
    )

    kwargs = data["milvus_client"].search_chunks.call_args.kwargs

    assert kwargs["tenant_id"] == str(data["tenant_id"])
    assert kwargs["limit"] == 5
    assert kwargs["collection_name"] == "enterprise_knowledge"


def test_empty_milvus_results(retrieval_setup):
    data = retrieval_setup
    data["milvus_client"].search_chunks.return_value = []

    results = data["service"].search(
        query="Unknown topic",
        tenant_id=data["tenant_id"],
    )

    assert results == []

    data["service"].chunk_repository.get_by_ids.assert_not_called()


def test_empty_query_raises_error(retrieval_setup):
    data = retrieval_setup

    with pytest.raises(ValueError):
        data["service"].search(
            query="   ",
            tenant_id=data["tenant_id"],
        )
