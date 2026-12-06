import { useEffect, useState } from 'react'
import {
  LayoutDashboard, Bot, Route, Activity,
  ClipboardCheck, BarChart3, ShieldCheck,
  Layers, RefreshCw, Cpu, Zap, DollarSign
} from 'lucide-react'
import {
  ResponsiveContainer, BarChart, Bar,
  XAxis, YAxis, Tooltip, CartesianGrid,
  PieChart, Pie, Cell, Legend
} from 'recharts'
import './App.css'
import Evaluations from './pages/Evaluations'
import Versions from './pages/Versions'
import Monitoring from './pages/Monitoring'
import Playground from './pages/Playground'

const pages = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'AI Playground', icon: Bot },
  { name: 'Intelligent Routing', icon: Route },
  { name: 'LLMOps Monitoring', icon: Activity },
  { name: 'Agent Evaluations', icon: ClipboardCheck },
  { name: 'Model Benchmarking', icon: BarChart3 },
  { name: 'Failure Recovery', icon: ShieldCheck },
  { name: 'Version Management', icon: Layers },
]

const colors = ['#818cf8', '#2dd4bf', '#f59e0b']

async function api(path) {
  const response = await fetch(path)

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`)
  }

  return response.json()
}

function Metric({ label, value, icon: Icon }) {
  return (
    <article className="metric">
      <div className="metric-label">
        {label}
        <Icon size={19} />
      </div>
      <strong>{value}</strong>
    </article>
  )
}

function App() {
  const [page, setPage] = useState('Overview')
  const [analytics, setAnalytics] = useState(null)
  const [health, setHealth] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  async function refresh() {
    setLoading(true)
    setError('')

    try {
      const [healthData, analyticsData] = await Promise.all([
        api('/health'),
        api('/api/v1/monitoring/analytics'),
      ])

      setHealth(healthData)
      setAnalytics(analyticsData)
    } catch (err) {
      setError(err.message)
      setHealth(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  const models = (analytics?.model_usage ?? []).map(model => ({
    ...model,
    name: model.model.replace('intelliroute-', ''),
  }))

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><Cpu size={25} /></div>
          <div>
            <h2>IntelliRoute AI</h2>
            <small>LLM Intelligence Platform</small>
          </div>
        </div>

        <p className="nav-label">WORKSPACE</p>

        <nav>
          {pages.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={page === name ? 'nav-item active' : 'nav-item'}
              onClick={() => setPage(name)}
            >
              <Icon size={19} />
              {name}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span className="simulation-dot" />
          {health?.provider_mode === 'mock'
            ? 'Simulation mode'
            : 'Provider mode: ' + (health?.provider_mode ?? 'Unknown')}
          <small>IntelliRoute AI v0.1.0</small>
        </div>
      </aside>

      <main className="main-content">
        <header className="page-header">
          <div>
            <p className="eyebrow">AI INFRASTRUCTURE / {page.toUpperCase()}</p>
            <h1>{page === 'Overview' ? 'Platform Overview' : page}</h1>
            <p className="muted">
              Monitor, evaluate and optimize your AI infrastructure.
            </p>
          </div>

          <div className="header-actions">
            <span className={health?.status === 'ok' ? 'online' : 'offline'}>
              {health?.status === 'ok' ? 'System online' : 'Status unavailable'}
            </span>

            <button className="refresh" onClick={refresh} disabled={loading}>
              <RefreshCw size={16} /> Refresh
            </button>
          </div>
        </header>

        <div className="notice">
          {health?.provider_mode === 'mock'
            ? 'Simulation mode. Provider results and costs are simulated, not real LLM performance.'
            : health?.provider_mode === 'ollama'
              ? 'Local LLM mode. Monitoring displays real-mode requests. Evaluation benchmarks use real local LLM results. Version management remains simulated.'
              : 'Provider mode unavailable.'}
        </div>

        {error && <div className="error">{error}</div>}
        {loading && <p className="muted">Loading platform statistics...</p>}

        {page === 'Overview' && analytics && (
          <>
            <section className="metrics-grid">
              <Metric label="Total requests"
                value={analytics.total_requests} icon={Activity} />
              <Metric label="Success rate"
                value={`${analytics.success_rate}%`} icon={ShieldCheck} />
              <Metric label="Average latency"
                value={`${analytics.average_latency_ms ?? 0} ms`} icon={Zap} />
              <Metric label={analytics.analytics_mode === 'real'
                  ? 'External API cost' : 'Simulated cost'}
                value={`$${analytics.total_cost_usd.toFixed(6)}`}
                icon={DollarSign} />
            </section>

            <section className="charts-grid">
              <article className="panel">
                <h3>Model latency comparison</h3>
                <p className="muted">Average response time in milliseconds</p>
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={models}>
                    <CartesianGrid stroke="#263247" strokeDasharray="3 3" />
                    <XAxis dataKey="name" stroke="#94a3b8" />
                    <YAxis stroke="#94a3b8" />
                    <Tooltip contentStyle={{
                      background: '#111827', border: '1px solid #334155'
                    }} />
                    <Bar dataKey="average_latency_ms"
                      name="Latency (ms)" fill="#818cf8" radius={[6,6,0,0]} />
                  </BarChart>
                </ResponsiveContainer>
              </article>

              <article className="panel">
                <h3>Model usage</h3>
                <p className="muted">Request distribution by model</p>
                <ResponsiveContainer width="100%" height={280}>
                  <PieChart>
                    <Pie data={models} dataKey="requests" nameKey="name"
                      innerRadius={60} outerRadius={95} paddingAngle={3}>
                      {models.map((model, index) => (
                        <Cell key={model.name} fill={colors[index % colors.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </article>
            </section>

            <section className="panel">
              <h3>Model performance</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>Requests</th>
                      <th>Latency</th>
                      <th>Success rate</th>
                      <th>{analytics.analytics_mode === 'real'
                        ? 'External API cost' : 'Simulated cost'}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {models.map(model => (
                      <tr key={model.model}>
                        <td>{model.model}</td>
                        <td>{model.requests}</td>
                        <td>{model.average_latency_ms} ms</td>
                        <td className="success">{model.success_rate}%</td>
                        <td>${model.total_cost_usd.toFixed(6)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="metrics-grid">
              <Metric label="Total tokens"
                value={analytics.total_tokens} icon={Cpu} />
              <Metric label="Fallback requests"
                value={analytics.recovery?.fallback_requests ?? 0}
                icon={Route} />
              <Metric label="Recovered requests"
                value={analytics.recovery?.recovered_requests ?? 0}
                icon={ShieldCheck} />
              <Metric label="Provider failures"
                value={analytics.recovery?.provider_failures ?? 0}
                icon={Activity} />
            </section>
          </>
        )}

        {page === 'AI Playground' && (
          <Playground key="playground" onGenerated={refresh} />
        )}

        {page === 'Intelligent Routing' && (
          <Playground key="routing" routingOnly />
        )}

        {page === 'LLMOps Monitoring' && (
          <Monitoring key="monitoring" />
        )}

        {page === 'Failure Recovery' && (
          <Monitoring key="recovery" recoveryOnly />
        )}

        {page === 'Agent Evaluations' && (
          <Evaluations key="evaluations" />
        )}

        {page === 'Model Benchmarking' && (
          <Evaluations key="benchmarking" benchmarkOnly />
        )}

        {page === 'Version Management' && (
          <Versions />
        )}

        {!['Overview', 'AI Playground', 'Intelligent Routing', 'LLMOps Monitoring', 'Failure Recovery', 'Agent Evaluations', 'Model Benchmarking', 'Version Management'].includes(page) && (
          <section className="panel">
            <h3>{page}</h3>
            <p className="muted">
              This module will be connected in the next development stage.
            </p>
          </section>
        )}
      </main>
    </div>
  )
}

export default App
