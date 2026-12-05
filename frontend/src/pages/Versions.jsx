import { useEffect, useState } from 'react'

export default function Versions() {
  const [model, setModel] = useState('intelliroute-lite')
  const [version, setVersion] = useState('')
  const [quality, setQuality] = useState('0.85')
  const [reliability, setReliability] = useState('0.99')
  const [latency, setLatency] = useState('200')
  const [data, setData] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function load(selectedModel) {
    const base = `/api/v1/versioning/models/${selectedModel}`

    const responses = await Promise.all([
      fetch(`${base}/versions`),
      fetch(`${base}/active`),
      fetch(`${base}/history`),
    ])

    if (responses.some(response => !response.ok)) {
      throw new Error('Unable to load version registry')
    }

    const [versions, active, history] = await Promise.all(
      responses.map(response => response.json())
    )

    setData({
      versions: versions.versions ?? [],
      active: active.active_version,
      events: history.events ?? [],
    })
  }

  useEffect(() => {
    setData(null)
    setMessage('')
    setError('')
    load(model).catch(err => setError(err.message))
  }, [model])

  async function action(operation) {
    setBusy(true)
    setError('')
    setMessage('')

    const payload = operation === 'rollback'
      ? { model, reason: 'Manual dashboard rollback' }
      : { model, version: version.trim() }

    if (['evaluate', 'check-degradation'].includes(operation)) {
      Object.assign(payload, {
        quality: Number(quality),
        reliability: Number(reliability),
        latency_ms: Number(latency),
      })
    }

    try {
      const response = await fetch(`/api/v1/versioning/${operation}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      const result = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof result.detail === 'string'
            ? result.detail
            : JSON.stringify(result.detail)
        )
      }

      setMessage(JSON.stringify(result, null, 2))
      await load(model)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const validMetrics =
    quality !== '' &&
    reliability !== '' &&
    latency !== '' &&
    Number(quality) >= 0 &&
    Number(quality) <= 1 &&
    Number(reliability) >= 0 &&
    Number(reliability) <= 1 &&
    Number(latency) >= 0

  return (
    <>
      <div className="notice">
        Simulation registry. Evaluation metrics are manually supplied.
        Registry activation does not yet switch the executing provider.
      </div>

      {error && <div className="error">{error}</div>}

      <section className="panel">
        <h3>Model lifecycle management</h3>

        <div className="module-form">
          <label>Model</label>
          <select
            value={model}
            disabled={busy}
            onChange={event => setModel(event.target.value)}
          >
            {['lite', 'balanced', 'pro'].map(name => (
              <option key={name} value={`intelliroute-${name}`}>
                intelliroute-{name}
              </option>
            ))}
          </select>

          <label>Version</label>
          <input
            value={version}
            onChange={event => setVersion(event.target.value)}
            placeholder="v1.0.0"
            maxLength={100}
          />

          <label>Quality score (0 to 1)</label>
          <input type="number" min="0" max="1" step="0.01"
            value={quality}
            onChange={event => setQuality(event.target.value)}
          />

          <label>Reliability (0 to 1)</label>
          <input type="number" min="0" max="1" step="0.01"
            value={reliability}
            onChange={event => setReliability(event.target.value)}
          />

          <label>Latency (ms)</label>
          <input type="number" min="0"
            value={latency}
            onChange={event => setLatency(event.target.value)}
          />
        </div>

        <div className="filter-bar">
          {[
            ['register', 'Register version'],
            ['evaluate', 'Evaluate version'],
            ['activate', 'Activate version'],
            ['check-degradation', 'Check degradation'],
            ['rollback', 'Manual rollback'],
          ].map(([operation, label]) => (
            <button
              key={operation}
              className="primary-button"
              disabled={
                busy ||
                (operation !== 'rollback' && !version.trim()) ||
                (['evaluate', 'check-degradation'].includes(operation) && !validMetrics)
              }
              onClick={() => action(operation)}
            >
              {label}
            </button>
          ))}
        </div>

        {message && <pre className="response-content">{message}</pre>}
      </section>

      <section className="panel">
        <h3>Active registry version</h3>
        <strong>{data?.active?.version ?? 'No active version'}</strong>
      </section>

      <section className="panel">
        <h3>Registered versions</h3>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Version</th>
                <th>Status</th>
                <th>Quality</th>
                <th>Reliability</th>
                <th>Latency</th>
              </tr>
            </thead>

            <tbody>
              {(data?.versions ?? []).map(item => (
                <tr key={item.version}>
                  <td>{item.version}</td>
                  <td>{item.status}</td>
                  <td>{item.quality ?? '-'}</td>
                  <td>{item.reliability ?? '-'}</td>
                  <td>{item.latency_ms ?? '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel">
        <h3>Version audit history</h3>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Version</th>
                <th>Action</th>
                <th>Reason</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {(data?.events ?? []).map((event, index) => (
                <tr key={index}>
                  <td>{event.version}</td>
                  <td>{event.action}</td>
                  <td>{event.reason}</td>
                  <td>{event.timestamp}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
