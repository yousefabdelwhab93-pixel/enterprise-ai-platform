
import { useState, type FormEvent } from 'react'
import { useSessionStorageState } from '../../hooks/useSessionStorageState'
import { evaluationService } from './evaluation.service'
import type {
  EvaluationRequest,
  EvaluationResponse,
  EvaluationSampleRequest,
} from './evaluation.types'
import './EvaluationPage.css'

interface SampleForm {
  question: string
  reference_answer: string
  chunk_ids: string
  relevance_scores: string
}

const createSample = (): SampleForm => ({
  question: '',
  reference_answer: '',
  chunk_ids: '',
  relevance_scores: '{}',
})

const parseSample = (sample: SampleForm): EvaluationSampleRequest => {
  const relevant_chunk_ids = sample.chunk_ids
    .split(/[\n,]+/)
    .map((id) => id.trim())
    .filter(Boolean)

  let relevance_scores: Record<string, number>

  try {
    const parsed: unknown = JSON.parse(sample.relevance_scores || '{}')

    if (
      typeof parsed !== 'object' ||
      parsed === null ||
      Array.isArray(parsed)
    ) {
      throw new Error('Relevance scores must be a JSON object.')
    }

    relevance_scores = parsed as Record<string, number>
  } catch {
    throw new Error('Invalid relevance scores JSON.')
  }

  if (new Set(relevant_chunk_ids).size !== relevant_chunk_ids.length) {
    throw new Error('Duplicate Chunk IDs are not allowed.')
  }

  for (const [id, score] of Object.entries(relevance_scores)) {
    if (!relevant_chunk_ids.includes(id)) {
      throw new Error(
        `Score for Chunk ID ${id} is not included in Relevant Chunk IDs.`,
      )
    }

    if (
      !Number.isInteger(score) ||
      score < 0 ||
      score > 3
    ) {
      throw new Error('Relevance scores must be integers from 0 to 3.')
    }
  }

  return {
    question: sample.question.trim(),
    reference_answer: sample.reference_answer.trim(),
    relevant_chunk_ids,
    relevance_scores,
  }
}

function formatMetric(value: number) {
  return `${(value * 100).toFixed(2)}%`
}

export default function EvaluationPage() {
  const [samples, setSamples] = useSessionStorageState<SampleForm[]>(
    'evaluation-samples',
    [createSample()],
  )

  const [limit, setLimit] = useSessionStorageState<number>(
    'evaluation-limit',
    5,
  )

  const [candidateLimit, setCandidateLimit] =
    useSessionStorageState<number>(
      'evaluation-candidate-limit',
      20,
    )

  const [result, setResult] =
    useSessionStorageState<EvaluationResponse | null>(
      'evaluation-result',
      null,
    )

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const updateSample = (
    index: number,
    field: keyof SampleForm,
    value: string,
  ) => {
    setSamples((current) =>
      current.map((sample, sampleIndex) =>
        sampleIndex === index
          ? { ...sample, [field]: value }
          : sample,
      ),
    )
  }

  const addSample = () => {
    setSamples((current) => [...current, createSample()])
  }

  const removeSample = (index: number) => {
    setSamples((current) => current.filter((_, i) => i !== index))
  }

  // Clear all saved evaluation data after user confirmation.
  const clearEvaluation = () => {
    const confirmed = window.confirm(
      'Are you sure you want to clear all evaluation samples, settings, and previous results?',
    )

    if (!confirmed) return

    setSamples([createSample()])
    setLimit(5)
    setCandidateLimit(20)
    setResult(null)
    setError('')
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    setResult(null)

    try {
      const parsedSamples = samples.map((sample) => {
        if (!sample.question.trim()) {
          throw new Error('Every evaluation sample needs a question.')
        }

        return parseSample(sample)
      })

      if (candidateLimit < limit) {
        throw new Error(
          'Candidate limit must be greater than or equal to result limit.',
        )
      }

      const payload: EvaluationRequest = {
        samples: parsedSamples,
        limit,
        candidate_limit: candidateLimit,
      }

      setLoading(true)
      const response = await evaluationService.runEvaluation(payload)
      setResult(response)
    } catch (err: unknown) {
      const message =
        err instanceof Error
          ? err.message
          : 'Evaluation failed. Please try again.'

      setError(message)
    } finally {
      setLoading(false)
    }
  }

  const metricLabels = [
    { key: 'recall@5', label: 'Recall@5' },
    { key: 'mrr@10', label: 'MRR@10' },
    { key: 'ndcg@10', label: 'NDCG@10' },
  ] as const

  return (
    <section className="evaluation-page">
      <header className="evaluation-header">
        <div>
          <span className="evaluation-eyebrow">RAG QUALITY & PERFORMANCE</span>
          <h2>Evaluation</h2>
          <p>
            Measure retrieval quality by comparing Hybrid Retrieval
            with Jina Reranking against your ground-truth dataset.
          </p>
        </div>

        <button
          type="button"
          className="evaluation-clear-button"
          onClick={clearEvaluation}
          disabled={loading}
        >
          Clear All
        </button>
      </header>

      <form onSubmit={handleSubmit}>
        <section className="evaluation-panel">
          <div className="evaluation-section-heading">
            <div>
              <h3>Evaluation Dataset</h3>
              <p>
                Add questions and identify the relevant knowledge chunks
                for each one.
              </p>
            </div>
            <span className="evaluation-count">
              {samples.length} {samples.length === 1 ? 'Sample' : 'Samples'}
            </span>
          </div>

          {samples.map((sample, index) => (
            <article className="evaluation-sample" key={index}>
              <div className="evaluation-sample-heading">
                <h4>Sample {index + 1}</h4>
                {samples.length > 1 && (
                  <button
                    type="button"
                    className="evaluation-remove"
                    onClick={() => removeSample(index)}
                  >
                    Remove
                  </button>
                )}
              </div>

              <label>Question *</label>
              <textarea
                value={sample.question}
                onChange={(event) =>
                  updateSample(index, 'question', event.target.value)
                }
                placeholder="Enter an evaluation question..."
                rows={3}
                required
              />

              <label>Reference Answer (Optional)</label>
              <textarea
                value={sample.reference_answer}
                onChange={(event) =>
                  updateSample(index, 'reference_answer', event.target.value)
                }
                placeholder="Enter the expected answer..."
                rows={2}
              />

              <label>Relevant Chunk IDs</label>
              <textarea
                value={sample.chunk_ids}
                onChange={(event) =>
                  updateSample(index, 'chunk_ids', event.target.value)
                }
                placeholder="Paste Chunk UUIDs, one per line or separated by commas..."
                rows={3}
              />

              <label>Relevance Scores (JSON, Optional)</label>
              <textarea
                className="evaluation-json-input"
                value={sample.relevance_scores}
                onChange={(event) =>
                  updateSample(index, 'relevance_scores', event.target.value)
                }
                placeholder={'{\n  "chunk-uuid": 3\n}'}
                rows={3}
              />
              <p className="evaluation-field-hint">
                Scores range from 0 to 3 and must belong to the relevant
                Chunk IDs. Unspecified relevant chunks receive score 1.
              </p>
            </article>
          ))}

          <button
            type="button"
            className="evaluation-add-button"
            onClick={addSample}
          >
            + Add Another Question
          </button>
        </section>

        <section className="evaluation-panel evaluation-settings">
          <div className="evaluation-section-heading">
            <div>
              <h3>Evaluation Settings</h3>
              <p>Configure retrieval depth for the evaluation run.</p>
            </div>
          </div>

          <div className="evaluation-settings-grid">
            <div>
              <label htmlFor="evaluation-limit">Final Results Limit</label>
              <select
                id="evaluation-limit"
                value={limit}
                onChange={(event) => setLimit(Number(event.target.value))}
              >
                {[3, 5, 10, 15, 20].map((value) => (
                  <option key={value} value={value}>
                    Top {value}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="candidate-limit">Candidate Limit</label>
              <select
                id="candidate-limit"
                value={candidateLimit}
                onChange={(event) =>
                  setCandidateLimit(Number(event.target.value))
                }
              >
                {[5, 10, 20, 40, 60, 80, 100].map((value) => (
                  <option key={value} value={value}>
                    {value} candidates
                  </option>
                ))}
              </select>
            </div>
          </div>

          <p className="evaluation-field-hint">
            Candidate limit must be greater than or equal to final results
            limit. The backend uses these candidates before reranking.
          </p>

          <button
            type="submit"
            className="evaluation-run-button"
            disabled={loading}
          >
            {loading ? 'Running Evaluation...' : 'Run Evaluation →'}
          </button>
        </section>
      </form>

      {error && <div className="evaluation-error">{error}</div>}

      {result && (
        <section className="evaluation-results">
          <div className="evaluation-section-heading">
            <div>
              <span className="evaluation-eyebrow">EVALUATION REPORT</span>
              <h3>Performance Comparison</h3>
              <p>
                Average metrics across {result.total_questions} questions.
              </p>
            </div>
            <span className="evaluation-count">
              {result.total_questions} Questions
            </span>
          </div>

          <div className="evaluation-metrics-grid">
            {metricLabels.map((metric) => (
              <article className="evaluation-metric-card" key={metric.key}>
                <span>{metric.label}</span>
                <div className="evaluation-metric-values">
                  <div>
                    <small>Hybrid</small>
                    <strong>
                      {formatMetric(
                        result.summary.hybrid_retrieval[metric.key],
                      )}
                    </strong>
                  </div>
                  <div>
                    <small>Reranking</small>
                    <strong>
                      {formatMetric(result.summary.reranking[metric.key])}
                    </strong>
                  </div>
                </div>
              </article>
            ))}
          </div>

          <div className="evaluation-panel">
            <h3>Question-level Results</h3>

            {result.results.map((item, index) => (
              <article className="evaluation-question-result" key={index}>
                <h4>
                  {index + 1}. {item.question}
                </h4>

                <div className="evaluation-table-wrapper">
                  <table className="evaluation-table">
                    <thead>
                      <tr>
                        <th>Stage</th>
                        <th>Recall@5</th>
                        <th>MRR@10</th>
                        <th>NDCG@10</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <td>Hybrid Retrieval</td>
                        <td>{formatMetric(item.hybrid_retrieval['recall@5'])}</td>
                        <td>{formatMetric(item.hybrid_retrieval['mrr@10'])}</td>
                        <td>{formatMetric(item.hybrid_retrieval['ndcg@10'])}</td>
                      </tr>
                      <tr>
                        <td>Jina Reranking</td>
                        <td>{formatMetric(item.reranking['recall@5'])}</td>
                        <td>{formatMetric(item.reranking['mrr@10'])}</td>
                        <td>{formatMetric(item.reranking['ndcg@10'])}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}
    </section>
  )
}
