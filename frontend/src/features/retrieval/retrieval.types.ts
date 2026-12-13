export type RetrievalMode = 'dense' | 'hybrid' | 'reranked'

export interface RetrievalRequest {
  query: string
  limit: number
}

export interface RetrievedChunk {
  id: string
  document_id: string
  chunk_index: number
  content: string
  char_count: number
  section_title: string
  section_number: string | null
  parent_title: string | null
  parent_number: string | null
  level: number
  created_at: string
}

export interface DenseRetrievalResult {
  chunk: RetrievedChunk
  distance: number
  rank: number
}

export interface HybridRetrievalResult {
  chunk: RetrievedChunk
  score: number
  rank: number
  dense_rank: number | null
  bm25_rank: number | null
}

export interface RerankedRetrievalResult {
  chunk: RetrievedChunk
  score: number
  rerank_score: number
  rank: number
  dense_rank: number | null
  bm25_rank: number | null
}

export interface RetrievalResponse<T> {
  query: string
  total: number
  results: T[]
}

export type DenseResponse = RetrievalResponse<DenseRetrievalResult>
export type HybridResponse = RetrievalResponse<HybridRetrievalResult>
export type RerankedResponse = RetrievalResponse<RerankedRetrievalResult>