import { useState } from 'react'
import { Send, Route, Zap } from 'lucide-react'

const strategies = [
  { value: 'balanced', label: 'Balanced' },
  { value: 'economy', label: 'Economy' },
  { value: 'performance', label: 'Performance' },
  { value: 'speed', label: 'Speed' },
]

export default function Playground({ routingOnly = false, onGenerated }) {
  const [prompt, setPrompt] = useState('')
  const [strategy, setStrategy] = useState('balanced')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    try {
      const endpoint = routingOnly
        ? '/api/v1/routing/recommend'
        : '/api/v1/generate'

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt, strategy }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : `Request failed (${response.status})`
        )
      }

      setResult(data)

      if (!routingOnly) onGenerated?.()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const decision = routingOnly ? result : result?.optimization

  return (
    <>
      <section className="panel">
        <h3>{routingOnly ? 'Routing strategy analyzer' : 'Generate AI response'}</h3>
        <p className="muted">
          {routingOnly
            ? 'Compare model rankings without executing a provider.'
            : 'Submit a prompt through the intelligent multi-model gateway.'}
        </p>

        <form onSubmit={submit} className="module-form">
          <label htmlFor="prompt">Your prompt</label>

          <textarea
            id="prompt"
            value={prompt}
            onChange={event => setPrompt(event.target.value)}
            placeholder="Explain how Docker containers work..."
            maxLength={20000}
            rows={6}
            required
          />

          <label htmlFor="strategy">Routing strategy</label>

          <select
            id="strategy"
            value={strategy}
            onChange={event => setStrategy(event.target.value)}
          >
            {strategies.map(item => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>

          <button
            className="primary-button"
            disabled={loading || !prompt.trim()}
          >
            {routingOnly ? <Route size={17} /> : <Send size={17} />}
            {loading
              ? 'Processing...'
              : routingOnly ? 'Analyze routing' : 'Generate response'}
          </button>
        </form>
      </section>

      {error && <div className="error">{error}</div>}

      {result?.response && (
        <section className="panel">
          <h3>Generated response</h3>
          <div className="response-content">
            {result.response.content}
          </div>

          <div className="detail-grid">
            <div>
              <small>Executed model</small>
              <strong>{result.response.model}</strong>
            </div>
            <div>
              <small>Executed version</small>
              <strong>{result.response.version ?? 'Default runtime'}</strong>
            </div>
            <div>
              <small>Latency</small>
              <strong>{result.response.latency_ms} ms</strong>
            </div>
            <div>
              <small>{result.response.simulated
                ? 'Simulated cost' : 'External API cost'}</small>
              <strong>${result.response.cost_usd.toFixed(6)}</strong>
            </div>
            <div>
              <small>Fallback used</small>
              <strong>{result.recovery?.fallback_used ? 'Yes' : 'No'}</strong>
            </div>
          </div>
        </section>
      )}

      {decision && (
        <>
          <section className="panel">
            <h3>Intelligent routing decision</h3>

            <div className="detail-grid">
              <div>
                <small>Task type</small>
                <strong>{decision.task_type}</strong>
              </div>
              <div>
                <small>Baseline model</small>
                <strong>{decision.baseline_model}</strong>
              </div>
              <div>
                <small>Recommended model</small>
                <strong>{decision.selected_model}</strong>
              </div>
              <div>
                <small>Selection score</small>
                <strong>{decision.selection_score ?? 'Not benchmarked'}</strong>
              </div>
            </div>

            <p className="selection-reason">
              <Zap size={18} />
              {decision.selection_reason}
            </p>
          </section>

          <section className="panel">
            <h3>Model rankings</h3>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Quality</th>
                    <th>Cost score</th>
                    <th>Speed score</th>
                    <th>Reliability</th>
                    <th>Overall</th>
                  </tr>
                </thead>
                <tbody>
                  {decision.rankings?.map(model => (
                    <tr key={model.model}>
                      <td>{model.model}</td>
                      <td>{model.quality_score.toFixed(3)}</td>
                      <td>{model.cost_score.toFixed(3)}</td>
                      <td>{model.latency_score.toFixed(3)}</td>
                      <td>{model.reliability_score.toFixed(3)}</td>
                      <td>{model.overall_score.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      {!!result?.runtime_monitoring?.length && (
        <section className="panel">
          <h3>Automatic runtime monitoring</h3>
          <p className="muted">
            Request-triggered monitoring of simulated providers.
          </p>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Version</th>
                  <th>Status</th>
                  <th>Observations</th>
                  <th>Reliability</th>
                  <th>Latency</th>
                  <th>Rollback</th>
                </tr>
              </thead>
              <tbody>
                {result.runtime_monitoring.map(item => (
                  <tr key={item.model}>
                    <td>{item.model}</td>
                    <td>{item.version ?? item.from_version ?? '-'}</td>
                    <td>{item.status}</td>
                    <td>{item.observations ?? '-'}</td>
                    <td>{item.observed_reliability == null
                      ? '-'
                      : `${(item.observed_reliability * 100).toFixed(1)}%`}</td>
                    <td>{item.observed_latency_ms == null
                      ? '-'
                      : `${item.observed_latency_ms.toFixed(2)} ms`}</td>
                    <td>{item.rolled_back
                      ? `Restored ${item.to_version}`
                      : item.rolled_back === false ? 'No' : '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {result?.recovery && (
        <section className="panel">
          <h3>Provider execution history</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Version</th>
                  <th>Status</th>
                  <th>Latency</th>
                </tr>
              </thead>
              <tbody>
                {result.recovery.attempts.map((attempt, index) => (
                  <tr key={index}>
                    <td>{attempt.model}</td>
                    <td>{attempt.version ?? 'Not recorded'}</td>
                    <td>{attempt.status}</td>
                    <td>{attempt.latency_ms} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  )
}
