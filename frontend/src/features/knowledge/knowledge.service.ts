import api from '../../services/api'
import type { RAGRequest, RAGResponse } from './knowledge.types'

export const knowledgeService = {
  async askQuestion(payload: RAGRequest): Promise<RAGResponse> {
    const response = await api.post<RAGResponse>(
      '/rag/ask',
      payload,
    )

    return response.data
  },
}