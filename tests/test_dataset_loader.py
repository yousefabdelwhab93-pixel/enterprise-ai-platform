
import json
import pytest

from backend.app.services.evaluation.dataset_loader import (
    load_evaluation_dataset,
)


def test_load_valid_dataset(tmp_path):
    dataset_file = tmp_path / "evaluation.jsonl"

    sample = {
        "question": "What is RAG?",
        "reference_answer": "Retrieval Augmented Generation.",
        "relevant_chunk_ids": ["chunk-001"],
        "relevance_scores": {"chunk-001": 3},
    }

    dataset_file.write_text(
        json.dumps(sample) + "\n",
        encoding="utf-8",
    )

    results = load_evaluation_dataset(dataset_file)

    assert len(results) == 1
    assert results[0].question == "What is RAG?"
    assert results[0].relevant_chunk_ids == ["chunk-001"]


def test_load_multiple_samples(tmp_path):
    dataset_file = tmp_path / "evaluation.jsonl"

    samples = [
        {"question": "Question 1"},
        {"question": "Question 2"},
    ]

    dataset_file.write_text(
        "\n".join(json.dumps(item) for item in samples),
        encoding="utf-8",
    )

    results = load_evaluation_dataset(dataset_file)

    assert len(results) == 2


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        load_evaluation_dataset("missing_dataset.jsonl")


def test_invalid_json(tmp_path):
    dataset_file = tmp_path / "invalid.jsonl"
    dataset_file.write_text("{invalid json}", encoding="utf-8")

    with pytest.raises(ValueError, match="line 1"):
        load_evaluation_dataset(dataset_file)


def test_missing_question_field(tmp_path):
    dataset_file = tmp_path / "invalid.jsonl"

    dataset_file.write_text(
        json.dumps({"reference_answer": "Some answer"}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="line 1"):
        load_evaluation_dataset(dataset_file)
