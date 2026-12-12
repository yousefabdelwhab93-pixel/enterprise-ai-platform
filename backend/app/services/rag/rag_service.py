
from uuid import UUID

from backend.app.integrations.llm.inception import InceptionLLMClient
from backend.app.services.rag.context_builder import ContextBuilder
from backend.app.services.rag.prompt import build_rag_messages
from backend.app.services.retrieval.reranking import RerankingService


class RAGService:

    def __init__(
        self,
        reranking_service: RerankingService,
        context_builder: ContextBuilder,
        llm_client: InceptionLLMClient,
    ):
        self.reranking_service = reranking_service
        self.context_builder = context_builder
        self.llm_client = llm_client

    def ask(
        self,
        question: str,
        tenant_id: UUID,
        limit: int = 5,
        candidate_limit: int = 20,
    ) -> dict:

        # 1. Retrieve and rerank relevant chunks.
        retrieval_results = self.reranking_service.search(
            query=question,
            tenant_id=tenant_id,
            limit=limit,
            candidate_limit=candidate_limit,
        )

        # 2. Build context and source metadata.
        context_data = self.context_builder.build(
            retrieval_results=retrieval_results,
            tenant_id=tenant_id,
        )

        # 3. Build the LLM prompt.
        messages = build_rag_messages(
            question=question,
            context=context_data["context"],
        )

        # 4. Generate the final answer.
        answer = self.llm_client.generate(
            messages=messages,
            temperature=0.1,
            max_tokens=1500,
        )

        return {
            "question": question,
            "answer": answer,
            "sources": context_data["sources"],
            "total_sources": len(context_data["sources"]),
        }
