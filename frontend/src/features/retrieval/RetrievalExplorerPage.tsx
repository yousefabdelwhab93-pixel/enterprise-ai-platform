
import { useState, type FormEvent } from 'react'
import { retrievalService } from './retrieval.service'
import { useSessionStorageState } from '../../hooks/useSessionStorageState'
import type {
  RetrievalMode,
  DenseRetrievalResult,
  HybridRetrievalResult,
  RerankedRetrievalResult,
} from './retrieval.types'
import './RetrievalExplorerPage.css'

type SearchResult =
  | DenseRetrievalResult
  | HybridRetrievalResult
  | RerankedRetrievalResult

const modes: {
  value: RetrievalMode
  label: string
  description: string
}[] = [
  {
    value: 'dense',
    label: 'Dense Search',
    description: 'Semantic similarity search using vector embeddings.',
  },
  {
    value: 'hybrid',
    label: 'Hybrid Search',
    description: 'Combines dense retrieval with BM25 keyword retrieval.',
  },
  {
    value: 'reranked',
    label: 'Reranked Search',
    description: 'Uses Jina Reranker to improve the final result ordering.',
  },
]

export default function RetrievalExplorerPage() {
  // Persistent page state
  const [query, setQuery] = useSessionStorageState(
    'retrieval-query',
    '',
  )

  const [limit, setLimit] = useSessionStorageState(
    'retrieval-limit',
    5,
  )

  const [mode, setMode] = useSessionStorageState<RetrievalMode>(
    'retrieval-mode',
    'hybrid',
  )

  const [results, setResults] = useSessionStorageState<SearchResult[]>(
    'retrieval-results',
    [],
  )

  const [searchedQuery, setSearchedQuery] = useSessionStorageState(
    'retrieval-searched-query',
    '',
  )

  const [hasSearched, setHasSearched] = useSessionStorageState(
    'retrieval-has-searched',
    false,
  )

  // Temporary UI state
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [copiedChunkId, setCopiedChunkId] = useState('')

  const clearAll = () => {
    const confirmed = window.confirm(
      'Are you sure you want to clear the search query, results, and settings?',
    )

    if (!confirmed) return

    setQuery('')
    setLimit(5)
    setMode('hybrid')
    setResults([])
    setSearchedQuery('')
    setHasSearched(false)

    setError('')
    setCopiedChunkId('')
  }

  const handleSearch = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    const cleanQuery = query.trim()

    if (!cleanQuery) {
      setError('Please enter a search query.')
      return
    }

    setLoading(true)
    setError('')
    setHasSearched(false)
    setResults([])
    setCopiedChunkId('')

    try {
      let response

      if (mode === 'dense') {
        response = await retrievalService.denseSearch({
          query: cleanQuery,
          limit,
        })
      } else if (mode === 'hybrid') {
        response = await retrievalService.hybridSearch({
          query: cleanQuery,
          limit,
        })
      } else {
        response = await retrievalService.rerankedSearch({
          query: cleanQuery,
          limit,
        })
      }

      setResults(response.results)
      setSearchedQuery(response.query)
      setHasSearched(true)
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          'Search failed. Please check the retrieval service and try again.',
      )
    } finally {
      setLoading(false)
    }
  }

  const handleCopyChunkId = async (chunkId: string) => {
    try {
      await navigator.clipboard.writeText(chunkId)
      setCopiedChunkId(chunkId)
    } catch {
      setError('Unable to copy Chunk ID. Please copy it manually.')
    }
  }

  const selectedMode = modes.find((item) => item.value === mode)!

  const getScore = (result: SearchResult) => {
    if ('rerank_score' in result) {
      return result.rerank_score.toFixed(4)
    }

    if ('distance' in result) {
      return result.distance.toFixed(4)
    }

    return result.score.toFixed(4)
  }

  const getScoreLabel = () => {
    if (mode === 'dense') return 'Vector Distance'
    if (mode === 'reranked') return 'Rerank Score'
    return 'Hybrid Score'
  }

  return (
    <section className="retrieval-page">
      <div className="retrieval-header">
        <div>
          <span className="retrieval-eyebrow">RAG DEVELOPMENT TOOLS</span>
          <h2>Retrieval Explorer</h2>
          <p>
            Experiment with retrieval strategies and inspect the knowledge
            chunks returned by your search pipeline.
          </p>
        </div>

        <button
          type="button"
          className="retrieval-clear-button"
          onClick={clearAll}
          disabled={loading}
        >
          Clear All
        </button>
      </div>

      <div className="retrieval-workspace">
        <div className="retrieval-panel">
          <div className="retrieval-panel-heading">
            <div>
              <h3>Search Configuration</h3>
              <p>Choose a retrieval strategy and enter your query.</p>
            </div>
          </div>

          <div className="retrieval-mode-grid">
            {modes.map((item) => (
              <button
                type="button"
                key={item.value}
                className={`retrieval-mode-card ${
                  mode === item.value ? 'selected' : ''
                }`}
                onClick={() => {
                  setMode(item.value)
                  setResults([])
                  setHasSearched(false)
                  setError('')
                }}
              >
                <span className="retrieval-mode-radio">
                  {mode === item.value ? '●' : '○'}
                </span>
                <strong>{item.label}</strong>
                <span>{item.description}</span>
              </button>
            ))}
          </div>

          <form onSubmit={handleSearch} className="retrieval-form">
            <label htmlFor="retrieval-query">Search Query</label>
            <textarea
              id="retrieval-query"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Ask something about your organization's knowledge..."
              maxLength={2000}
              rows={4}
            />

            <div className="retrieval-form-bottom">
              <div className="retrieval-limit-control">
                <label htmlFor="retrieval-limit">Results limit</label>
                <select
                  id="retrieval-limit"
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

              <button
                type="submit"
                className="retrieval-search-button"
                disabled={loading || !query.trim()}
              >
                {loading ? 'Searching...' : 'Run Search →'}
              </button>
            </div>
          </form>
        </div>

        <div className="retrieval-results-section">
          <div className="retrieval-results-heading">
            <div>
              <h3>Search Results</h3>
              <p>
                {hasSearched
                  ? `Results for "${searchedQuery}"`
                  : 'Your retrieved knowledge chunks will appear here.'}
              </p>
            </div>

            {hasSearched && (
              <span className="retrieval-result-count">
                {results.length} results
              </span>
            )}
          </div>

          {error && <div className="retrieval-error">{error}</div>}

          {loading && (
            <div className="retrieval-empty">
              <div className="retrieval-spinner" />
              <p>Running {selectedMode.label}...</p>
            </div>
          )}

          {!loading && !error && !hasSearched && (
            <div className="retrieval-empty">
              <span className="retrieval-empty-icon">⌕</span>
              <h3>Ready to explore</h3>
              <p>
                Select a retrieval method, enter a query, and run your first
                search.
              </p>
            </div>
          )}

          {!loading && hasSearched && results.length === 0 && (
            <div className="retrieval-empty">
              <h3>No results found</h3>
              <p>Try a different query or another retrieval strategy.</p>
            </div>
          )}

          {!loading &&
            results.map((result) => (
              <article
                className="retrieval-result-card"
                key={result.chunk.id}
              >
                <div className="retrieval-result-top">
                  <div className="retrieval-result-rank">
                    Rank #{result.rank}
                  </div>
                  <div className="retrieval-result-score">
                    <span>{getScoreLabel()}</span>
                    <strong>{getScore(result)}</strong>
                  </div>
                </div>

                <div className="retrieval-chunk-heading">
                  <h4>
                    {result.chunk.section_title || 'Untitled section'}
                  </h4>
                  {result.chunk.section_number && (
                    <span>Section {result.chunk.section_number}</span>
                  )}
                </div>

                {result.chunk.parent_title && (
                  <p className="retrieval-parent-title">
                    Parent: {result.chunk.parent_title}
                    {result.chunk.parent_number
                      ? ` (${result.chunk.parent_number})`
                      : ''}
                  </p>
                )}

                <p className="retrieval-chunk-content">
                  {result.chunk.content}
                </p>

                <div className="retrieval-result-metadata">
                  <span>Chunk #{result.chunk.chunk_index}</span>
                  <span>{result.chunk.char_count.toLocaleString()} chars</span>
                  <span>Level {result.chunk.level}</span>

                  {'dense_rank' in result && result.dense_rank !== null && (
                    <span>Dense rank: #{result.dense_rank}</span>
                  )}

                  {'bm25_rank' in result && result.bm25_rank !== null && (
                    <span>BM25 rank: #{result.bm25_rank}</span>
                  )}

                  {'score' in result && mode === 'reranked' && (
                    <span>RRF score: {result.score.toFixed(5)}</span>
                  )}
                </div>

                <div className="retrieval-document-id">
                  <div className="retrieval-chunk-id">
                    <strong>Chunk ID:</strong>
                    <code>{result.chunk.id}</code>
                    <button
                      type="button"
                      onClick={() => handleCopyChunkId(result.chunk.id)}
                      className="retrieval-copy-button"
                    >
                      {copiedChunkId === result.chunk.id
                        ? 'Copied!'
                        : 'Copy ID'}
                    </button>
                  </div>

                  <div>
                    <strong>Document ID:</strong> {result.chunk.document_id}
                  </div>
                </div>
              </article>
            ))}
        </div>
      </div>
    </section>
  )
}
