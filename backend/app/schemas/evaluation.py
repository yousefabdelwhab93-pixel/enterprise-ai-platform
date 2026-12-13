
from pydantic import BaseModel, Field, ConfigDict


class EvaluationSampleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1)
    reference_answer: str = ""
    relevant_chunk_ids: list[str] = Field(default_factory=list)
    relevance_scores: dict[str, int] = Field(default_factory=dict)


class EvaluationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    samples: list[EvaluationSampleRequest] = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)
    candidate_limit: int = Field(default=20, ge=1, le=100)


class EvaluationResponse(BaseModel):
    total_questions: int
    summary: dict
    results: list[dict]
