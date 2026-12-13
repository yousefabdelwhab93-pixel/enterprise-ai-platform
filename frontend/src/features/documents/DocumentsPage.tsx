
import { useEffect, useState } from 'react'
import type { ChangeEvent } from 'react'
import { documentsService } from './documents.service'
import type { Document } from './documents.types'
import './DocumentsPage.css'

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [uploading, setUploading] = useState(false)

  const [processingId, setProcessingId] = useState<string | null>(null)
  const [downloadingId, setDownloadingId] = useState<string | null>(null)
  const [deletingId, setDeletingId] = useState<string | null>(null)

  const loadDocuments = async (showLoading = false) => {
    try {
      setError('')

      if (showLoading) {
        setLoading(true)
      }

      const data = await documentsService.getAll()
      setDocuments(data)
    } catch {
      setError('Failed to load documents. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadDocuments()
  }, [])

  const handleUpload = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return

    try {
      setUploading(true)
      setError('')
      setSuccess('')

      await documentsService.upload(file)

      setSuccess('Document uploaded successfully.')
      await loadDocuments()
    } catch {
      setError('Document upload failed. Please try again.')
    } finally {
      setUploading(false)
      event.target.value = ''
    }
  }

  const handleProcess = async (doc: Document) => {
    try {
      setProcessingId(doc.id)
      setError('')
      setSuccess('')

      await documentsService.process(doc.id)

      setSuccess(`Processing started for "${doc.filename}".`)
      await loadDocuments()
    } catch {
      setError(`Failed to process "${doc.filename}". Please try again.`)
    } finally {
      setProcessingId(null)
    }
  }

  const handleDownload = async (doc: Document) => {
    try {
      setDownloadingId(doc.id)
      setError('')
      setSuccess('')

      const blob = await documentsService.download(doc.id)
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')

      link.href = url
      link.download = doc.filename
      document.body.appendChild(link)
      link.click()
      link.remove()

      window.URL.revokeObjectURL(url)

      setSuccess(`"${doc.filename}" downloaded successfully.`)
    } catch {
      setError(`Failed to download "${doc.filename}". Please try again.`)
    } finally {
      setDownloadingId(null)
    }
  }

  const handleDelete = async (doc: Document) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${doc.filename}"?`,
    )

    if (!confirmed) return

    try {
      setDeletingId(doc.id)
      setError('')
      setSuccess('')

      await documentsService.delete(doc.id)

      setSuccess(`"${doc.filename}" deleted successfully.`)
      await loadDocuments()
    } catch {
      setError(`Failed to delete "${doc.filename}". Please try again.`)
    } finally {
      setDeletingId(null)
    }
  }

  const processedCount = documents.filter(
    (doc) => doc.status === 'processed',
  ).length

  const pendingCount = documents.filter(
    (doc) => doc.status === 'uploaded',
  ).length

  return (
    <section className="documents-page">
      <div className="documents-header">
        <div>
          <span className="documents-eyebrow">KNOWLEDGE BASE</span>
          <h2>Documents</h2>
          <p>Manage the documents that power your AI knowledge assistant.</p>
        </div>

        <label className="documents-upload-button">
          {uploading ? 'Uploading...' : '+ Upload Document'}
          <input
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={handleUpload}
            disabled={uploading}
            hidden
          />
        </label>
      </div>

      {error && <div className="documents-error">{error}</div>}
      {success && <div className="documents-success">{success}</div>}

      <div className="documents-summary">
        <div className="documents-stat">
          <span>Total Documents</span>
          <strong>{documents.length}</strong>
        </div>

        <div className="documents-stat">
          <span>Processed</span>
          <strong>{processedCount}</strong>
        </div>

        <div className="documents-stat">
          <span>Pending</span>
          <strong>{pendingCount}</strong>
        </div>
      </div>

      <div className="documents-table-container">
        <div className="documents-table-heading">
          <div>
            <h3>All Documents</h3>
            <p>Your uploaded knowledge sources</p>
          </div>

          <button
            className="documents-refresh-button"
            onClick={() => void loadDocuments(true)}
            type="button"
            disabled={loading}
          >
            {loading ? 'Refreshing...' : 'Refresh'}
          </button>
        </div>

        {loading ? (
          <div className="documents-empty">Loading documents...</div>
        ) : documents.length === 0 ? (
          <div className="documents-empty">
            <span className="documents-empty-icon">▤</span>
            <h3>No documents yet</h3>
            <p>
              Upload your first document to start building your knowledge base.
            </p>
          </div>
        ) : (
          <div className="documents-list">
            {documents.map((doc) => {
              const canProcess =
                doc.status === 'uploaded' || doc.status === 'failed'

              return (
                <div className="document-row" key={doc.id}>
                  <div className="document-file-icon">▤</div>

                  <div className="document-info">
                    <strong>{doc.filename}</strong>
                    <span>
                      {doc.file_type} · {(doc.file_size / 1024).toFixed(1)} KB
                    </span>
                  </div>

                  <span className={`document-status ${doc.status}`}>
                    {doc.status}
                  </span>

                  <div className="document-actions">
                    {canProcess && (
                      <button
                        className="document-action-button process-button"
                        type="button"
                        onClick={() => void handleProcess(doc)}
                        disabled={processingId !== null}
                      >
                        {processingId === doc.id ? 'Processing...' : 'Process'}
                      </button>
                    )}

                    <button
                      className="document-action-button download-button"
                      type="button"
                      onClick={() => void handleDownload(doc)}
                      disabled={downloadingId !== null}
                    >
                      {downloadingId === doc.id ? 'Downloading...' : 'Download'}
                    </button>

                    <button
                      className="document-action-button delete-button"
                      type="button"
                      onClick={() => void handleDelete(doc)}
                      disabled={deletingId !== null}
                    >
                      {deletingId === doc.id ? 'Deleting...' : 'Delete'}
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </section>
  )
}
