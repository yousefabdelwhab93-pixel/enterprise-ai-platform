
from dataclasses import dataclass, field


@dataclass
class EvaluationSample:
    question: str
    reference_answer: str = ""
    relevant_chunk_ids: list[str] = field(default_factory=list)
    relevance_scores: dict[str, int] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.question.strip():
            raise ValueError("Evaluation question cannot be empty.")

        if any(score < 0 or score > 3 for score in self.relevance_scores.values()):
            raise ValueError("Relevance scores must be between 0 and 3.")

        if len(self.relevant_chunk_ids) != len(set(self.relevant_chunk_ids)):
            raise ValueError("Duplicate relevant chunk IDs are not allowed.")

        if not set(self.relevance_scores).issubset(set(self.relevant_chunk_ids)):
            raise ValueError(
                "Relevance scores must belong to relevant chunk IDs."
            )
