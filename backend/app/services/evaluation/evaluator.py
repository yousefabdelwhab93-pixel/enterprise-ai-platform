
from backend.app.services.evaluation.dataset import EvaluationSample
from backend.app.services.evaluation.retrieval_metrics import (
    evaluate_retrieval,
)


class RetrievalEvaluator:
    """
    Evaluates Hybrid Retrieval and Jina Reranking
    against an independent ground-truth dataset.
    """

    @staticmethod
    def extract_chunk_ids(results: list[dict]) -> list[str]:
        return [
            str(result["chunk"].id)
            for result in results
        ]

    def evaluate_sample(
        self,
        sample: EvaluationSample,
        hybrid_results: list[dict],
        reranked_results: list[dict],
    ) -> dict:

        sample.validate()

        relevant_ids = set(sample.relevant_chunk_ids)

        # Assign default relevance 1 when a relevant chunk
        # has no explicit graded relevance score.
        relevance_scores = {
            chunk_id: sample.relevance_scores.get(chunk_id, 1)
            for chunk_id in relevant_ids
        }

        hybrid_ids = self.extract_chunk_ids(hybrid_results)
        reranked_ids = self.extract_chunk_ids(reranked_results)

        return {
            "question": sample.question,
            "hybrid_retrieval": evaluate_retrieval(
                retrieved_ids=hybrid_ids,
                relevant_ids=relevant_ids,
                relevance_scores=relevance_scores,
            ),
            "reranking": evaluate_retrieval(
                retrieved_ids=reranked_ids,
                relevant_ids=relevant_ids,
                relevance_scores=relevance_scores,
            ),
        }
