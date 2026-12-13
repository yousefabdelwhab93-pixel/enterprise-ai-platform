import api from '../../services/api'
import type {
  DenseResponse,
  HybridResponse,
  RerankedResponse,
  RetrievalRequest,
} from './retrieval.types'

export const retrievalService = {
  async denseSearch(payload: RetrievalRequest): Promise<DenseResponse> {
    const response = await api.post<DenseResponse>(
      '/retrieval/search',
      payload,
    )
    return response.data
  },

  async hybridSearch(payload: RetrievalRequest): Promise<HybridResponse> {
    const response = await api.post<HybridResponse>(
      '/retrieval/hybrid-search',
      payload,
    )
    return response.data
  },

  async rerankedSearch(payload: RetrievalRequest): Promise<RerankedResponse> {
    const response = await api.post<RerankedResponse>(
      '/retrieval/reranked-search',
      payload,
    )
    return response.data
  },
}