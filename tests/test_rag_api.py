
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.dependencies import (
    get_current_user,
    get_rag_service,
)


@pytest.fixture
def setup_rag_api():
    tenant_id = uuid4()

    user = SimpleNamespace(
        id=uuid4(),
        tenant_id=tenant_id,
        role="admin",
    )

    rag_service = MagicMock()

    rag_service.ask.return_value = {
        "question": "What is RAG?",
        "answer": "RAG combines retrieval and generation. [1]",
        "total_sources": 1,
        "sources": [
            {
                "source_id": 1,
                "document_id": str(uuid4()),
                "filename": "rag_guide.pdf",
                "chunk_id": str(uuid4()),
                "chunk_index": 0,
                "section_title": "Introduction",
                "section_number": "1",
                "score": 0.95,
            }
        ],
    }

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_rag_service] = lambda: rag_service

    client = TestClient(app)

    yield client, user, rag_service

    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_rag_service, None)


def test_ask_returns_answer_and_sources(setup_rag_api):
    client, user, rag_service = setup_rag_api

    response = client.post(
        "/api/v1/rag/ask",
        json={"question": "What is RAG?", "limit": 5},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"] == (
        "RAG combines retrieval and generation. [1]"
    )
    assert data["total_sources"] == 1
    assert data["sources"][0]["filename"] == "rag_guide.pdf"

    rag_service.ask.assert_called_once_with(
        question="What is RAG?",
        tenant_id=user.tenant_id,
        limit=5,
        candidate_limit=20,
    )


def test_ask_rejects_empty_question(setup_rag_api):
    client, user, rag_service = setup_rag_api

    response = client.post(
        "/api/v1/rag/ask",
        json={"question": ""},
    )

    assert response.status_code == 422
    rag_service.ask.assert_not_called()


def test_ask_rejects_invalid_limit(setup_rag_api):
    client, user, rag_service = setup_rag_api

    response = client.post(
        "/api/v1/rag/ask",
        json={"question": "What is RAG?", "limit": 100},
    )

    assert response.status_code == 422
    rag_service.ask.assert_not_called()
