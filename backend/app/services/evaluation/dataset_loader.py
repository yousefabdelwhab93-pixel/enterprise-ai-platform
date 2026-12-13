
import json
from pathlib import Path

from backend.app.services.evaluation.dataset import EvaluationSample


def load_evaluation_dataset(
    file_path: str | Path,
) -> list[EvaluationSample]:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Evaluation dataset not found: {path}"
        )

    samples = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                data = json.loads(line)

                sample = EvaluationSample(
                    question=data["question"],
                    reference_answer=data.get("reference_answer", ""),
                    relevant_chunk_ids=data.get("relevant_chunk_ids", []),
                    relevance_scores=data.get("relevance_scores", {}),
                )

                sample.validate()
                samples.append(sample)

            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
                raise ValueError(
                    f"Invalid dataset entry at line {line_number}: {error}"
                ) from error

    return samples
