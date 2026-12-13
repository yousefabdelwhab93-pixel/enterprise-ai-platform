
import api from '../../services/api'
import type {
  EvaluationRequest,
  EvaluationResponse,
} from './evaluation.types'

export const evaluationService = {
  async runEvaluation(
    payload: EvaluationRequest,
  ): Promise<EvaluationResponse> {
    const response = await api.post<EvaluationResponse>(
      '/rag/evaluate',
      payload,
    )

    return response.data
  },
}
