import { useEffect, useState } from 'react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts'

function normalize(data, key) {
  if (Array.isArray(data)) return data
  return Object.entries(data ?? {}).map(([name, value]) => ({
    ...value,
    [key]: name,
  }))
}

export default function Evaluations({ benchmarkOnly = false }) {
  const [data, setData] = useState(null)
  const [dataset, setDataset] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  async function refresh() {
    setLoading(true)
    setError('')

    try {
      const responses = await Promise.all([
        fetch('/api/v1/agents/analytics'),
        fetch('/api/v1/agents/dataset'),
      ])

      if (responses.some(response => !response.ok)) {
        throw new Error('Unable to load evaluation data')
      }

      const [analytics, cases] = await Promise.all(
        responses.map(response => response.json())
      )

      setData(analytics)
      setDataset(cases)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  const summary = data?.summary ?? {}
  const models = normalize(data?.model_summaries, 'model')
  const tasks = normalize(data?.task_summaries, 'task_type')

  const rows = benchmarkOnly ? models : tasks
  const nameKey = benchmarkOnly ? 'model' : 'task_type'

  const chartData = rows.map(item => ({
    ...item,
    name: String(item[nameKey] ?? '').replace('intelliroute-', ''),
  }))

  const metrics = [
    ['Evaluation cases', dataset?.total_cases ?? 0],
    ['Completed evaluations', summary.completed_evaluations ?? 0],
    ['Average quality', Number(summary.average_quality_score ?? 0).toFixed(3)],
    ['Passed evaluations', summary.passed_evaluations ?? 0],
    ['Pass rate', `${summary.pass_rate ?? 0}%`],
    ['Failed executions', summary.failed_evaluations ?? 0],
  ]

  return (
    <>
      <div className="notice">
        {data?.benchmark_mode === 'real'
          ? 'Real local LLM benchmark results. Quality scores are heuristic measurements, not verified factual accuracy.'
          : data?.benchmark_mode === 'simulated'
            ? 'Stored simulated benchmark results using placeholder responses.'
            : 'Benchmark results are not yet available.'}
      </div>

      {error && <div className="error">{error}</div>}
      {loading && <p className="muted">Loading evaluation results...</p>}

      <section className="metrics-grid">
        {metrics.map(([label, value]) => (
          <article className="metric" key={label}>
            <div className="metric-label">{label}</div>
            <strong>{value}</strong>
          </article>
        ))}
      </section>

      <section className="panel">
        <h3>{benchmarkOnly ? 'Model benchmark comparison' : 'Task evaluation results'}</h3>

        <p className="muted">
          Dataset: {data?.dataset_version ?? 'agent_v1'}
        </p>

        <button className="refresh" onClick={refresh} disabled={loading}>
          Refresh results
        </button>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>{benchmarkOnly ? 'Model' : 'Task type'}</th>
                <th>Quality score</th>
                <th>Average latency</th>
                <th>{data?.benchmark_mode === 'real'
                  ? 'External API cost'
                  : 'Simulated cost'}</th>
              </tr>
            </thead>

            <tbody>
              {rows.map((item, index) => (
                <tr key={index}>
                  <td>{item[nameKey]}</td>
                  <td>{Number(item.average_quality_score ?? 0).toFixed(3)}</td>
                  <td>{item.average_latency_ms ?? 0} ms</td>
                  <td>${Number(item.total_cost_usd ?? 0).toFixed(6)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="charts-grid">
        <article className="panel">
          <h3>Quality comparison</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={chartData}>
              <CartesianGrid stroke="#263247" strokeDasharray="3 3" />
              <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
              <YAxis domain={[0, 1]} stroke="#94a3b8" />
              <Tooltip contentStyle={{ background: '#111827' }} />
              <Bar
                dataKey="average_quality_score"
                name="Quality score"
                fill="#818cf8"
                radius={[6, 6, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </article>

        <article className="panel">
          <h3>Latency comparison</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={chartData}>
              <CartesianGrid stroke="#263247" strokeDasharray="3 3" />
              <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
              <YAxis stroke="#94a3b8" />
              <Tooltip contentStyle={{ background: '#111827' }} />
              <Bar
                dataKey="average_latency_ms"
                name="Latency (ms)"
                fill="#2dd4bf"
                radius={[6, 6, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </article>
      </section>
    </>
  )
}
