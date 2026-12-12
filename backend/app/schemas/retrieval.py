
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
# Single Dense Retrieval Result
# --------------------------------------------------

class RetrievalResult(BaseModel):

    chunk: RetrievedChunkResponse

    distance: float
    rank: int


# --------------------------------------------------
# Dense Retrieval Response
# --------------------------------------------------

class RetrievalResponse(BaseModel):

    query: str
    total: int

    results: list[RetrievalResult]


# --------------------------------------------------
# Single Hybrid Retrieval Result
# --------------------------------------------------

class HybridRetrievalResult(BaseModel):

    chunk: RetrievedChunkResponse

    score: float
    rank: int

    dense_rank: int | None = None
    bm25_rank: int | None = None


# --------------------------------------------------
# Hybrid Retrieval Response
# --------------------------------------------------

class HybridRetrievalResponse(BaseModel):

    query: str
    total: int

    results: list[HybridRetrievalResult]


# --------------------------------------------------
# Single Reranked Retrieval Result
# --------------------------------------------------

class RerankedRetrievalResult(BaseModel):

    chunk: RetrievedChunkResponse

    # Original RRF score
    score: float

    # Cross-Encoder relevance score
    rerank_score: float

    # Final rank after reranking
    rank: int

    # Original retrieval ranks
    dense_rank: int | None = None
    bm25_rank: int | None = None


# --------------------------------------------------
# Reranked Retrieval Response
# --------------------------------------------------

class RerankedRetrievalResponse(BaseModel):

    query: str
    total: int

    results: list[RerankedRetrievalResult]
