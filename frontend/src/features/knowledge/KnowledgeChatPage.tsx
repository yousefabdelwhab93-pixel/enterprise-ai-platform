
import { useState, type FormEvent } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import { knowledgeService } from './knowledge.service'
import type { RAGResponse } from './knowledge.types'
import './KnowledgeChatPage.css'

export default function KnowledgeChatPage() {
  const [question, setQuestion] = useState('')
  const [limit, setLimit] = useState(5)
  const [result, setResult] = useState<RAGResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')

  const isArabic = (text: string) =>
    /[\u0600-\u06FF]/.test(text)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    if (!question.trim() || isLoading) return

    setIsLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await knowledgeService.askQuestion({
        question: question.trim(),
        limit,
      })

      setResult(response)
    } catch {
      setError(
        'Unable to get an answer. Please check your connection and try again.',
      )
    } finally {
      setIsLoading(false)
    }
  }

  const handleNewQuestion = () => {
    setQuestion('')
    setResult(null)
    setError('')
  }

  return (
    <section className="knowledge-content">
      <div className="knowledge-heading">
        <span className="welcome-eyebrow">
          NEXORA INTELLIGENCE
        </span>

        <h2>Knowledge Assistant</h2>

        <p>
          Explore your organization's knowledge through intelligent
          AI-powered search and retrieval.
        </p>
      </div>

      <form className="knowledge-form" onSubmit={handleSubmit}>
        <div className="knowledge-input-heading">
          <label htmlFor="knowledge-question">
            Ask your knowledge base
          </label>

          <span>{question.length}/2000</span>
        </div>

        <textarea
          id="knowledge-question"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask a question about your organization's documents..."
          maxLength={2000}
          rows={4}
          disabled={isLoading}
        />

        <div className="knowledge-form-footer">
          <label className="source-limit-control" htmlFor="source-limit">
            Sources

            <select
              id="source-limit"
              value={limit}
              onChange={(event) => setLimit(Number(event.target.value))}
              disabled={isLoading}
            >
              {[3, 5, 8, 10, 15, 20].map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </label>

          <button
            className="ask-button"
            type="submit"
            disabled={isLoading || !question.trim()}
          >
            {isLoading ? (
              <>
                <span className="button-spinner" />
                Thinking...
              </>
            ) : (
              <>
                Ask NEXORA
                <span aria-hidden="true">↗</span>
              </>
            )}
          </button>
        </div>
      </form>

      {!result && !isLoading && !error && (
        <div className="knowledge-empty-state">
          <div className="empty-state-icon">✧</div>
          <h3>Your knowledge, one question away.</h3>
          <p>
            Ask questions about your uploaded documents and let
            NEXORA retrieve relevant information and generate
            context-based answers.
          </p>
        </div>
      )}

      {error && (
        <div className="knowledge-error" role="alert">
          <strong>Something went wrong</strong>
          <p>{error}</p>
        </div>
      )}

      {isLoading && (
        <div className="knowledge-loading" role="status">
          <span className="loading-spinner" />
          <div>
            <strong>Searching your knowledge base</strong>
            <p>
              Retrieving relevant documents and generating your answer...
            </p>
          </div>
        </div>
      )}

      {result && (
        <div className="knowledge-result">
          <div className="result-toolbar">
            <div>
              <span className="result-eyebrow">RESPONSE</span>
              <h3>AI Generated Answer</h3>
            </div>

            <button
              type="button"
              className="new-question-button"
              onClick={handleNewQuestion}
            >
              + New question
            </button>
          </div>

          <article className="answer-card">
            <div className="answer-card-header">
              <div className="answer-icon">✧</div>
              <div>
                <strong>NEXORA Assistant</strong>
                <span>Knowledge-based response</span>
              </div>
            </div>

            <div
              className="answer-text"
              dir={isArabic(result.answer) ? 'rtl' : 'ltr'}
            >
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {result.answer}
              </ReactMarkdown>
            </div>
          </article>

          <section className="sources-section">
            <div className="sources-heading">
              <div>
                <span className="result-eyebrow">REFERENCES</span>
                <h3>Retrieved Sources</h3>
              </div>

              <span className="source-count">
                {result.total_sources} sources
              </span>
            </div>

            {result.sources.length === 0 ? (
              <p className="no-sources">
                No sources were returned.
              </p>
            ) : (
              <div className="sources-list">
                {result.sources.map((source) => (
                  <article
                    className="source-card"
                    key={source.chunk_id}
                  >
                    <div className="source-card-top">
                      <span className="source-file-icon">PDF</span>
                      <span className="source-reference">
                        Source {source.source_id}
                      </span>
                    </div>

                    <h4>{source.filename}</h4>

                    {source.section_title && (
                      <p className="source-section-title">
                        {source.section_title}
                      </p>
                    )}

                    {source.section_number && (
                      <span className="source-section-number">
                        Section {source.section_number}
                      </span>
                    )}

                    <div className="source-metadata">
                      <span>Chunk #{source.chunk_index}</span>

                      {source.score !== null && (
                        <span>
                          Score: {source.score.toFixed(4)}
                        </span>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        </div>
      )}
    </section>
  )
}
