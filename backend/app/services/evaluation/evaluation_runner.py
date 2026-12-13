
from uuid import UUID

from backend.app.services.evaluation.dataset import EvaluationSample
from backend.app.services.evaluation.evaluator import RetrievalEvaluator
from backend.app.services.retrieval.reranking import RerankingService


class EvaluationRunner:
    """
    Runs retrieval and reranking evaluation
    over a complete evaluation dataset.
    """

    def __init__(
        self,
        reranking_service: RerankingService,
        evaluator: RetrievalEvaluator,
    ):
        self.reranking_service = reranking_service
        self.evaluator = evaluator

    def run(
        self,
        dataset: list[EvaluationSample],
        tenant_id: UUID,
        limit: int = 5,
        candidate_limit: int = 20,
    ) -> dict:

        if not dataset:
            raise ValueError("Evaluation dataset cannot be empty.")

        sample_results = []

        for sample in dataset:

            sample.validate()

            # Retrieve results from both stages.
            retrieval_data = (
                self.reranking_service.search_with_intermediate_results(
                    query=sample.question,
                    tenant_id=tenant_id,
                    limit=limit,
                    candidate_limit=candidate_limit,
                )
            )

            # Evaluate Hybrid and Jina results.
            evaluation_result = self.evaluator.evaluate_sample(
                sample=sample,
                hybrid_results=retrieval_data["hybrid_results"],
                reranked_results=retrieval_data["reranked_results"],
            )

            sample_results.append(evaluation_result)

        # Calculate average metrics across all questions.
        stages = ["hybrid_retrieval", "reranking"]

        summary = {}

        for stage in stages:
            metric_names = sample_results[0][stage].keys()

            summary[stage] = {
                metric: sum(
                    result[stage][metric]
                    for result in sample_results
                ) / len(sample_results)
                for metric in metric_names
            }

        return {
            "total_questions": len(sample_results),
            "summary": summary,
            "results": sample_results,
        }
