
from uuid import UUID

from backend.app.services.retrieval.hybrid_retrieval import (
    HybridRetrievalService,
)
from backend.app.integrations.reranking.jina import (
    JinaRerankerClient,
)


class RerankingService:
    """
    Reranks Hybrid Retrieval candidates using Jina Cross-Encoder.
    """

    def __init__(
        self,
        hybrid_retrieval: HybridRetrievalService,
        reranker: JinaRerankerClient,
    ):
        self.hybrid_retrieval = hybrid_retrieval
        self.reranker = reranker

    def search(
        self,
        query: str,
        tenant_id: UUID,
        limit: int = 5,
        candidate_limit: int = 20,
    ) -> list[dict]:

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if not isinstance(tenant_id, UUID):
            raise ValueError("Invalid tenant ID.")

        if limit <= 0:
            raise ValueError("Limit must be greater than zero.")

        if candidate_limit < limit:
            raise ValueError(
                "Candidate limit must be greater than or equal to limit."
            )

        clean_query = query.strip()

        # 1. Retrieve a larger candidate pool from Hybrid Search.
        candidates = self.hybrid_retrieval.search(
            query=clean_query,
            tenant_id=tenant_id,
            limit=candidate_limit,
            candidate_limit=candidate_limit,
        )

        if not candidates:
            return []

        # 2. Extract chunk content for reranking.
        documents = [
            candidate["chunk"].content
            for candidate in candidates
        ]

        # 3. Get relevance scores from Jina Cross-Encoder.
        reranked_results = self.reranker.rerank(
            query=clean_query,
            documents=documents,
        )

        # 4. Map reranker results to original Hybrid candidates.
        final_results = []

        for item in reranked_results:
            candidate = candidates[item["index"]]

            final_results.append({
                **candidate,
                "rerank_score": item["relevance_score"],
            })

        # 5. Return final top-k results.
        return [
            {
                **result,
                "rank": rank,
            }
            for rank, result in enumerate(
                final_results[:limit],
                start=1,
            )
        ]
