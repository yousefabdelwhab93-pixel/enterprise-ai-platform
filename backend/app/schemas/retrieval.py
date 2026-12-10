
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------
# Retrieval Request
# --------------------------------------------------

class RetrievalRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
    )

    limit: int = Field(
        default=5,
        ge=1,
        le=20,
    )


# --------------------------------------------------
# Retrieved Chunk
# --------------------------------------------------

class RetrievedChunkResponse(BaseModel):

    id: UUID
    document_id: UUID

    chunk_index: int
    content: str
    char_count: int

    section_title: str
    section_number: str | None = None

    parent_title: str | None = None
    parent_number: str | None = None

    level: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# Single Retrieval Result
# --------------------------------------------------

class RetrievalResult(BaseModel):

    chunk: RetrievedChunkResponse

    distance: float
    rank: int


# --------------------------------------------------
# Retrieval Response
# --------------------------------------------------

class RetrievalResponse(BaseModel):

    query: str
    total: int

    results: list[RetrievalResult]
