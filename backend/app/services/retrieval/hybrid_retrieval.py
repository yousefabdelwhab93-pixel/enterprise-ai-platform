
from uuid import UUID

from backend.app.services.retrieval.dense_retrieval import (
    DenseRetrievalService,
)
from backend.app.services.retrieval.bm25_retrieval import (
    BM25RetrievalService,
)


class HybridRetrievalService:
    """
    Combines Dense and BM25 retrieval using
    Reciprocal Rank Fusion (RRF).
    """

    def __init__(
        self,
        dense_retrieval: DenseRetrievalService,
        bm25_retrieval: BM25RetrievalService,
        rrf_k: int = 60,
    ):
        if rrf_k <= 0:
            raise ValueError("RRF k must be greater than zero")

        self.dense_retrieval = dense_retrieval
        self.bm25_retrieval = bm25_retrieval
        self.rrf_k = rrf_k

    def search(
        self,
        query: str,
        tenant_id: UUID,
        limit: int = 5,
        candidate_limit: int | None = None,
    ) -> list[dict]:
        """
        Execute Dense and BM25 retrieval,
        then merge their rankings using RRF.
        """

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty")

        if limit <= 0:
            raise ValueError("Limit must be greater than zero")

        if not isinstance(tenant_id, UUID):
            raise ValueError("Invalid tenant ID")

        if candidate_limit is None:
            candidate_limit = max(limit * 4, 20)

        if candidate_limit < limit:
            raise ValueError(
                "Candidate limit must be greater than or equal to limit"
            )

        clean_query = query.strip()

        # 1. Retrieve candidates from both search engines.
        dense_results = self.dense_retrieval.search(
            query=clean_query,
            tenant_id=tenant_id,
            limit=candidate_limit,
        )

        bm25_results = self.bm25_retrieval.search(
            query=clean_query,
            tenant_id=tenant_id,
            limit=candidate_limit,
        )

        # 2. Calculate RRF scores.
        fused_results = {}

        for result in dense_results:
            chunk = result["chunk"]
            chunk_id = chunk.id

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    "chunk": chunk,
                    "score": 0.0,
                    "dense_rank": None,
                    "bm25_rank": None,
                }

            rank = result["rank"]

            fused_results[chunk_id]["score"] += (
                1.0 / (self.rrf_k + rank)
            )

            fused_results[chunk_id]["dense_rank"] = rank

        for result in bm25_results:
            chunk = result["chunk"]
            chunk_id = chunk.id

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    "chunk": chunk,
                    "score": 0.0,
                    "dense_rank": None,
                    "bm25_rank": None,
                }

            rank = result["rank"]

            fused_results[chunk_id]["score"] += (
                1.0 / (self.rrf_k + rank)
            )

            fused_results[chunk_id]["bm25_rank"] = rank

        # 3. Sort by the combined RRF score.
        ranked_results = sorted(
            fused_results.values(),
            key=lambda item: item["score"],
            reverse=True,
        )

        # 4. Return the final top-k results.
        return [
            {
                **result,
                "rank": rank,
            }
            for rank, result in enumerate(
                ranked_results[:limit],
                start=1,
            )
        ]
