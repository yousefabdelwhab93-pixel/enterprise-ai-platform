
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.dependencies import (
    get_current_user,
    get_db,
    get_evaluation_runner,
)


@pytest.fixture
def setup_api():
    tenant_id = uuid4()
    chunk_id = uuid4()

    user = SimpleNamespace(
        id=uuid4(),
        tenant_id=tenant_id,
        role="admin",
    )

    db = MagicMock()
    db.scalars.return_value.all.return_value = [chunk_id]

    evaluation_runner = MagicMock()
    evaluation_runner.run.return_value = {
        "total_questions": 1,
        "summary": {
            "hybrid_retrieval": {
                "recall@5": 0.8,
                "mrr@10": 0.7,
                "ndcg@10": 0.75,
            },
            "reranking": {
                "recall@5": 1.0,
                "mrr@10": 1.0,
                "ndcg@10": 0.95,
            },
        },
        "results": [],
    }

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_evaluation_runner] = (
        lambda: evaluation_runner
    )

    client = TestClient(app)

    yield client, user, chunk_id, db, evaluation_runner

    app.dependency_overrides.clear()


def make_payload(chunk_id):
    return {
        "samples": [
            {
                "question": "What is RAG?",
                "reference_answer": "Retrieval Augmented Generation.",
                "relevant_chunk_ids": [str(chunk_id)],
                "relevance_scores": {
                    str(chunk_id): 3
                },
            }
        ],
        "limit": 5,
        "candidate_limit": 20,
    }


def test_admin_can_run_evaluation(setup_api):
    client, user, chunk_id, db, runner = setup_api

    response = client.post(
        "/api/v1/rag/evaluate",
        json=make_payload(chunk_id),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_questions"] == 1
    assert data["summary"]["hybrid_retrieval"]["recall@5"] == 0.8
    assert data["summary"]["reranking"]["recall@5"] == 1.0

    runner.run.assert_called_once()


def test_non_admin_cannot_run_evaluation(setup_api):
    client, user, chunk_id, db, runner = setup_api

    user.role = "user"

    response = client.post(
        "/api/v1/rag/evaluate",
        json=make_payload(chunk_id),
    )

    assert response.status_code == 403

    runner.run.assert_not_called()


def test_evaluation_rejects_chunk_from_another_tenant(setup_api):
    client, user, chunk_id, db, runner = setup_api

    db.scalars.return_value.all.return_value = []

    response = client.post(
        "/api/v1/rag/evaluate",
        json=make_payload(chunk_id),
    )

    assert response.status_code == 400
    assert "tenant" in response.json()["detail"].lower()

    runner.run.assert_not_called()
