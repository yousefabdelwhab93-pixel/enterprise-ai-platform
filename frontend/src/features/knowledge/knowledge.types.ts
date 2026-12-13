
export interface RAGRequest {
  question: string
  limit: number
}

export interface RAGSource {
  source_id: number
  document_id: string
  filename: string
  chunk_id: string
  chunk_index: number
  section_title: string | null
  section_number: string | null
  score: number | null
}

export interface RAGResponse {
  question: string
  answer: string
  total_sources: number
  sources: RAGSource[]
}
