
import api from '../../services/api'
import type { Document, DocumentUpdate } from './documents.types'

export const documentsService = {
  async getAll(): Promise<Document[]> {
    const response = await api.get<Document[]>('/documents/')
    return response.data
  },

  async upload(file: File): Promise<Document> {
    const formData = new FormData()
    formData.append('file', file)

    const response = await api.post<Document>(
      '/documents/upload',
      formData,
    )

    return response.data
  },

  async process(documentId: string): Promise<Document> {
    const response = await api.post<Document>(
      `/documents/${documentId}/process`,
    )
    return response.data
  },

  async download(documentId: string): Promise<Blob> {
    const response = await api.get(
      `/documents/${documentId}/download`,
      { responseType: 'blob' },
    )
    return response.data
  },

  async update(
    documentId: string,
    payload: DocumentUpdate,
  ): Promise<Document> {
    const response = await api.patch<Document>(
      `/documents/${documentId}`,
      payload,
    )
    return response.data
  },

  async delete(documentId: string): Promise<void> {
    await api.delete(`/documents/${documentId}`)
  },
}
