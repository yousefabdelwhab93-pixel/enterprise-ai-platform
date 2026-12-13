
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

    def search_with_intermediate_results(
        self,
        query: str,
        tenant_id: UUID,
        limit: int = 5,
        candidate_limit: int = 20,
    ) -> dict:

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

        # 1. Hybrid Retrieval.
        hybrid_results = self.hybrid_retrieval.search(
            query=clean_query,
            tenant_id=tenant_id,
            limit=candidate_limit,
            candidate_limit=candidate_limit,
        )

        if not hybrid_results:
            return {
                "hybrid_results": [],
                "reranked_results": [],
            }

        # 2. Prepare documents for Jina.
        documents = [
            result["chunk"].content
            for result in hybrid_results
        ]

        # 3. Jina Reranking.
        reranked_items = self.reranker.rerank(
            query=clean_query,
            documents=documents,
        )

        # 4. Map Jina results to original candidates.
        final_results = []

        for item in reranked_items:
            candidate = hybrid_results[item["index"]]

            final_results.append({
                **candidate,
                "rerank_score": item["relevance_score"],
            })

        # 5. Assign ranks to all reranked results.
        reranked_results = [
            {
                **result,
                "rank": rank,
            }
            for rank, result in enumerate(
                final_results,
                start=1,
            )
        ]

        return {
            "hybrid_results": hybrid_results,
            "reranked_results": reranked_results,
        }

    def search(
        self,
        query: str,
        tenant_id: UUID,
        limit: int = 5,
        candidate_limit: int = 20,
    ) -> list[dict]:

        results = self.search_with_intermediate_results(
            query=query,
            tenant_id=tenant_id,
            limit=limit,
            candidate_limit=candidate_limit,
        )

        # Preserve the original behavior for RAGService.
        return results["reranked_results"][:limit]
