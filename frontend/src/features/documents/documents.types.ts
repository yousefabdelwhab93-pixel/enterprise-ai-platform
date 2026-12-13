
export interface Document {
  id: string
  tenant_id: string
  uploaded_by: string | null
  filename: string
  file_type: string
  file_size: number
  storage_path: string
  extracted_text: string | null
  status: 'uploaded' | 'processing' | 'processed' | 'failed'
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface DocumentUpdate {
  is_active: boolean
}
