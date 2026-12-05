import { useEffect, useState } from 'react'

export default function Monitoring({ recoveryOnly = false }) {
  const [logs, setLogs] = useState([])
  const [analytics, setAnalytics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('all')
  const [selected, setSelected] = useState(null)

  async function refresh() {
    setLoading(true)
    setError('')

    try {
      const responses = await Promise.all([
        fetch('/api/v1/monitoring/logs?limit=100'),
        fetch('/api/v1/monitoring/analytics'),
      ])

      if (responses.some(response => !response.ok)) {
        throw new Error('Unable to load monitoring data')
      }

      const [logData, analyticsData] = await Promise.all(
        responses.map(response => response.json())
      )

      setLogs(logData.logs ?? [])
      setAnalytics(analyticsData)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  const recovery = analytics?.recovery

  const filtered = logs.filter(log => {
    if (recoveryOnly && !log.fallback_used && log.status !== 'failed') {
      return false
    }

    if (filter === 'fallback') return log.fallback_used
    if (filter === 'all') return true

    return log.status === filter
  })

  const metrics = recoveryOnly
    ? [
        ['Fallback requests', recovery?.fallback_requests ?? 0],
        ['Recovered requests', recovery?.recovered_requests ?? 0],
        ['Unrecoverable requests', recovery?.unrecoverable_requests ?? 0],
        ['Recovery rate', `${recovery?.recovery_rate ?? 0}%`],
        ['Provider failures', recovery?.provider_failures ?? 0],
        ['Provider timeouts', recovery?.provider_timeouts ?? 0],
        ['Provider attempts', recovery?.total_provider_attempts ?? 0],
        ['Recovery latency', `${recovery?.average_recovery_latency_ms ?? 0} ms`],
      ]
    : [
        ['Total requests', analytics?.total_requests ?? 0],
        ['Successful requests', analytics?.successful_requests ?? 0],
        ['Failed requests', analytics?.failed_requests ?? 0],
        ['Success rate', `${analytics?.success_rate ?? 0}%`],
        ['Input tokens', analytics?.total_input_tokens ?? 0],
        ['Output tokens', analytics?.total_output_tokens ?? 0],
        ['Average latency', `${analytics?.average_latency_ms ?? 0} ms`],
        [analytics?.analytics_mode === 'real'
          ? 'External API cost' : 'Simulated cost', `$${(analytics?.total_cost_usd ?? 0).toFixed(6)}`],
      ]

  return (
    <>
      {error && <div className="error">{error}</div>}
      {loading && <p className="muted">Loading monitoring data...</p>}

      <section className="metrics-grid">
        {metrics.map(([label, value]) => (
          <article className="metric" key={label}>
            <div className="metric-label">{label}</div>
            <strong>{value}</strong>
          </article>
        ))}
      </section>

      <section className="panel">
        <h3>{recoveryOnly ? 'Failure and recovery history' : 'Request history'}</h3>

        <p className="muted">
          Latest 100 requests for the current provider mode.
          Select a request to inspect its provider attempts.
        </p>

        <div className="filter-bar">
          <select
            aria-label="Filter requests"
            value={filter}
            onChange={event => setFilter(event.target.value)}
          >
            <option value="all">All requests</option>
            <option value="success">Successful</option>
            <option value="failed">Failed</option>
            <option value="fallback">Fallback used</option>
          </select>

          <button className="refresh" onClick={refresh} disabled={loading}>
            Refresh data
          </button>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>Model</th>
                <th>Executed version</th>
                <th>Status</th>
                <th>Latency</th>
                <th>Fallback</th>
                <th>Attempts</th>
                <th>Details</th>
              </tr>
            </thead>

            <tbody>
              {filtered.map(log => (
                <tr key={log.request_id}>
                  <td>{new Date(log.timestamp).toLocaleString()}</td>
                  <td>{log.model}</td>
                  <td>{log.attempts?.find(attempt =>
                    attempt.status === 'success'
                  )?.version ?? 'Not recorded'}</td>
                  <td className={log.status === 'success' ? 'success' : 'failed-text'}>
                    {log.status}
                  </td>
                  <td>{log.latency_ms} ms</td>
                  <td>{log.fallback_used ? 'Yes' : 'No'}</td>
                  <td>{log.attempt_count}</td>
                  <td>
                    <button
                      className="refresh"
                      onClick={() => setSelected(log)}
                    >
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {!filtered.length && !loading && (
          <p className="muted">No matching requests found.</p>
        )}
      </section>

      {selected && (
        <section className="panel">
          <h3>Request details</h3>

          <p className="muted">{selected.request_id}</p>

          <div className="detail-grid">
            <div>
              <small>Primary model</small>
              <strong>{selected.primary_model ?? 'Not recorded'}</strong>
            </div>
            <div>
              <small>Recorded model</small>
              <strong>{selected.model}</strong>
            </div>
            <div>
              <small>Complexity</small>
              <strong>{selected.complexity}</strong>
            </div>
            <div>
              <small>Provider mode</small>
              <strong>{selected.simulated ? 'Simulated' : 'Real'}</strong>
            </div>
          </div>

          <h3>Provider attempts</h3>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Version</th>
                  <th>Status</th>
                  <th>Latency</th>
                  <th>Error</th>
                </tr>
              </thead>
              <tbody>
                {(selected.attempts ?? []).map((attempt, index) => (
                  <tr key={index}>
                    <td>{attempt.model}</td>
                    <td>{attempt.version ?? 'Not recorded'}</td>
                    <td>{attempt.status}</td>
                    <td>{attempt.latency_ms} ms</td>
                    <td>{attempt.error ?? '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {!selected.attempts?.length && (
            <p className="muted">Attempt history was not recorded for this request.</p>
          )}

          <button className="refresh" onClick={() => setSelected(null)}>
            Close details
          </button>
        </section>
      )}
    </>
  )
}
