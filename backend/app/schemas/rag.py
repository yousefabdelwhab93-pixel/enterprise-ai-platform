
from pydantic import BaseModel, Field, ConfigDict


class RAGRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
    )

    limit: int = Field(
        default=5,
        ge=1,
        le=20,
    )


class RAGSource(BaseModel):
    source_id: int
    document_id: str
    filename: str
    chunk_id: str
    chunk_index: int
    section_title: str | None = None
    section_number: str | None = None
    score: float | None = None


class RAGResponse(BaseModel):
    question: str
    answer: str
    total_sources: int
    sources: list[RAGSource]

    model_config = ConfigDict(from_attributes=True)
