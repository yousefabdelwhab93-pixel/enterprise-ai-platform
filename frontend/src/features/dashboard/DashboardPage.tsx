import { useEffect, useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import { dashboardService } from './dashboard.service'
import type { DashboardSummary } from './dashboard.types'
import './DashboardPage.css'

interface Metric {
  label: string
  value: number
  description: string
  icon: string
}

export default function DashboardPage() {
  const { user } = useAuth()

  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let isMounted = true

    const loadDashboard = async () => {
      try {
        setLoading(true)
        setError('')

        const data = await dashboardService.getSummary()

        if (isMounted) {
          setSummary(data)
        }
      } catch (err: any) {
        if (isMounted) {
          setError(
            err.response?.data?.detail ||
            'Unable to load dashboard data. Please try again.'
          )
        }
      } finally {
        if (isMounted) {
          setLoading(false)
        }
      }
    }

    loadDashboard()

    return () => {
      isMounted = false
    }
  }, [])

  const metrics: Metric[] = summary
    ? [
        {
          label: 'Total Documents',
          value: summary.total_documents ?? 0,
          description: 'Active documents in your workspace',
          icon: '▤',
        },
        {
          label: 'Processed',
          value: summary.processed_documents ?? 0,
          description: 'Successfully processed documents',
          icon: '✓',
        },
        {
          label: 'Processing',
          value: summary.processing_documents ?? 0,
          description: 'Documents currently processing',
          icon: '◷',
        },
        {
          label: 'Uploaded',
          value: summary.uploaded_documents ?? 0,
          description: 'Waiting for processing',
          icon: '↑',
        },
        {
          label: 'Failed',
          value: summary.failed_documents ?? 0,
          description: 'Documents requiring attention',
          icon: '!',
        },
        {
          label: 'Knowledge Chunks',
          value: summary.total_chunks ?? 0,
          description: 'Stored document chunks',
          icon: '▦',
        },
        ...(summary.active_users !== null
          ? [
              {
                label: 'Active Users',
                value: summary.active_users,
                description: 'Active members in your tenant',
                icon: '♙',
              },
            ]
          : []),
      ].filter((metric) => {
        if (metric.label === 'Active Users') return true

        const fieldMap: Record<string, number | null> = {
          'Total Documents': summary.total_documents,
          Processed: summary.processed_documents,
          Processing: summary.processing_documents,
          Uploaded: summary.uploaded_documents,
          Failed: summary.failed_documents,
          'Knowledge Chunks': summary.total_chunks,
        }

        return fieldMap[metric.label] !== null
      })
    : []

  return (
    <section className="dashboard-content">
      <div className="welcome-section">
        <div>
          <span className="welcome-eyebrow">OVERVIEW</span>
          <h2>
            Welcome back, {user?.full_name?.split(' ')[0] || 'there'}.
          </h2>
          <p>Your intelligent knowledge workspace is ready.</p>
        </div>

        <div className="welcome-decoration">N</div>
      </div>

      <div className="section-heading">
        <div>
          <h2>Workspace Overview</h2>
          <p>Monitor your documents, knowledge base, and workspace activity.</p>
        </div>
      </div>

      {loading && (
        <div className="dashboard-state">
          <div className="dashboard-spinner" />
          <p>Loading workspace statistics...</p>
        </div>
      )}

      {!loading && error && (
        <div className="dashboard-error">
          <p>{error}</p>
          <button onClick={() => window.location.reload()}>
            Try Again
          </button>
        </div>
      )}

      {!loading && !error && metrics.length > 0 && (
        <div className="dashboard-metrics">
          {metrics.map((metric) => (
            <article className="metric-card" key={metric.label}>
              <div className="metric-card-top">
                <span className="metric-label">{metric.label}</span>
                <span className="metric-icon">{metric.icon}</span>
              </div>

              <strong className="metric-value">
                {metric.value.toLocaleString()}
              </strong>

              <p className="metric-description">{metric.description}</p>
            </article>
          ))}
        </div>
      )}

      {!loading && !error && metrics.length === 0 && (
        <div className="dashboard-state">
          <h3>No statistics available</h3>
          <p>Your account does not currently have access to dashboard metrics.</p>
        </div>
      )}
    </section>
  )
}