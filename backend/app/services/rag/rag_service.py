
from contextlib import nullcontext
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
        langfuse_client=None,
    ):
        self.reranking_service = reranking_service
        self.context_builder = context_builder
        self.llm_client = llm_client
        self.langfuse_client = langfuse_client

    def ask(
        self,
        question: str,
        tenant_id: UUID,
        limit: int = 5,
        candidate_limit: int = 20,
    ) -> dict:

        trace_context = (
            self.langfuse_client.start_as_current_observation(
                name="rag-query",
                as_type="span",
                metadata={
                    "tenant_id": str(tenant_id),
                    "limit": limit,
                    "candidate_limit": candidate_limit,
                },
            )
            if self.langfuse_client is not None
            else nullcontext()
        )

        with trace_context as trace:

            # Record the user's question in the root observation.
            if trace:
                trace.update(
                    input={
                        "question": question,
                    }
                )

            # 1. Retrieval and reranking.
            retrieval_context = (
                self.langfuse_client.start_as_current_observation(
                    name="retrieval-and-reranking",
                    as_type="span",
                )
                if self.langfuse_client is not None
                else nullcontext()
            )

            with retrieval_context as retrieval_span:
                retrieval_results = self.reranking_service.search(
                    query=question,
                    tenant_id=tenant_id,
                    limit=limit,
                    candidate_limit=candidate_limit,
                )

                if retrieval_span:
                    retrieval_span.update(
                        metadata={
                            "results_count": len(retrieval_results),
                        }
                    )

            # 2. Context building.
            context_context = (
                self.langfuse_client.start_as_current_observation(
                    name="context-building",
                    as_type="span",
                )
                if self.langfuse_client is not None
                else nullcontext()
            )

            with context_context as context_span:
                context_data = self.context_builder.build(
                    retrieval_results=retrieval_results,
                    tenant_id=tenant_id,
                )

                if context_span:
                    context_span.update(
                        metadata={
                            "sources_count": len(context_data["sources"]),
                        }
                    )

            # 3. Prompt building.
            prompt_context = (
                self.langfuse_client.start_as_current_observation(
                    name="prompt-building",
                    as_type="span",
                )
                if self.langfuse_client is not None
                else nullcontext()
            )

            with prompt_context as prompt_span:
                messages = build_rag_messages(
                    question=question,
                    context=context_data["context"],
                )

                if prompt_span:
                    prompt_span.update(
                        metadata={
                            "messages_count": len(messages),
                        }
                    )

            # 4. LLM generation.
            generation_context = (
                self.langfuse_client.start_as_current_observation(
                    name="llm-generation",
                    as_type="generation",
                    model_parameters={
                        "temperature": 0.1,
                        "max_tokens": 1500,
                    },
                )
                if self.langfuse_client is not None
                else nullcontext()
            )

            with generation_context as generation:
                answer = self.llm_client.generate(
                    messages=messages,
                    temperature=0.1,
                    max_tokens=1500,
                )

                if generation:
                    generation.update(
                        metadata={
                            "status": "completed",
                        }
                    )

            result = {
                "question": question,
                "answer": answer,
                "sources": context_data["sources"],
                "total_sources": len(context_data["sources"]),
            }

            # Record the final answer in the root observation.
            if trace:
                trace.update(
                    output={
                        "status": "completed",
                        "answer": answer,
                        "total_sources": len(context_data["sources"]),
                    }
                )

            return result
