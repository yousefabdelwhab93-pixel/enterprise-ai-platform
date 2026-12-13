
export interface EvaluationSampleRequest {
  question: string
  reference_answer: string
  relevant_chunk_ids: string[]
  relevance_scores: Record<string, number>
}

export interface EvaluationRequest {
  samples: EvaluationSampleRequest[]
  limit: number
  candidate_limit: number
}

export interface RetrievalMetrics {
  'recall@5': number
  'mrr@10': number
  'ndcg@10': number
}

export interface EvaluationSampleResult {
  question: string
  hybrid_retrieval: RetrievalMetrics
  reranking: RetrievalMetrics
}

export interface EvaluationResponse {
  total_questions: number
  summary: {
    hybrid_retrieval: RetrievalMetrics
    reranking: RetrievalMetrics
  }
  results: EvaluationSampleResult[]
}
