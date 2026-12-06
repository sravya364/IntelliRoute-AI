# IntelliRoute AI

### Evaluation-Driven, Self-Optimizing and Self-Healing LLM Infrastructure

## Problem Statement

AI applications increasingly depend on multiple language models.
However, selecting a suitable model for every request is challenging
because models differ in response quality, latency, reliability
and operational cost.

Provider failures can also interrupt applications, while deploying
poor-performing model versions can reduce system reliability.

IntelliRoute AI addresses these challenges through intelligent
model routing, automated failure recovery, evaluation-driven
optimization and centralized infrastructure monitoring.

## Key Features

- Real local LLM integration using Ollama
- Automatic task classification
- Intelligent multi-model routing
- Cost, quality, latency and reliability-aware optimization
- Economy, Performance, Speed and Balanced routing strategies
- Automated provider fallback and timeout handling
- Task-specific agent evaluation framework
- Benchmark-driven model selection
- Adaptive routing using observed runtime statistics
- Request monitoring and execution history
- Token usage and external API cost tracking
- Model version registry and quality gates
- Simulated automatic model version rollback
- Interactive infrastructure management dashboard
- Docker containerization
- GitHub Actions continuous integration

## System Architecture

```mermaid
flowchart TD
    A[User Request] --> B[FastAPI Gateway]
    B --> C[Task Classification]
    C --> D[Intelligent Routing Engine]
    E[Benchmark Profiles] --> D
    F[Runtime Statistics] --> D
    D --> G[Provider Execution]
    G --> H{Execution Successful?}
    H -->|Yes| I[Response]
    H -->|No| J[Fallback Provider]
    J --> G
    G --> K[Monitoring and Logging]
    K --> F
    K --> L[React Dashboard]
```

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.11 |
| Backend | FastAPI, Pydantic, HTTPX |
| Frontend | React, Vite |
| Visualization | Recharts |
| Database | SQLite |
| Local LLM Runtime | Ollama |
| AI Models | Qwen2.5 |
| Testing | Pytest, ESLint |
| Containerization | Docker, Docker Compose |
| Web Server | Nginx |
| Continuous Integration | GitHub Actions |
| Version Control | Git, GitHub |

## Supported Models

| Logical Model | Real Model | Status |
|---|---|---|
| IntelliRoute Lite | qwen2.5:0.5b | Tested |
| IntelliRoute Balanced | qwen2.5:1.5b | Tested |
| IntelliRoute Pro | qwen2.5:3b | Configurable, not benchmarked |

## Real Benchmark Results

The real benchmark contains 24 evaluation cases across four
task categories, evaluated using two local language models.

| Metric | Result |
|---|---|
| Evaluation cases | 24 |
| Total evaluations | 48 |
| Completed evaluations | 48 |
| Failed executions | 0 |
| Passed evaluations | 20 |
| Evaluation pass rate | 41.67% |
| Average quality score | 0.6164 |
| Average latency | 10050.51 ms |
| External API cost | $0.00 |

### Model Comparison

| Model | Quality Score | Pass Rate | Average Latency |
|---|---:|---:|---:|
| Lite | 0.5667 | 29.17% | 6701.45 ms |
| Balanced | 0.6661 | 54.17% | 13399.57 ms |

### Task Evaluation Results

| Task | Pass Rate |
|---|---:|
| Coding | 100% |
| Reasoning | 25% |
| Summarization | 41.67% |
| Question Answering | 0% |

Evaluation scores are heuristic measurements, not verified
factual accuracy or proof of functional code correctness.
Local inference has no external API charges, but consumes
computing resources and electricity.

## Dashboard Modules

- Platform Overview
- AI Playground
- Intelligent Routing
- Agent Evaluations
- Model Benchmarks
- Request Monitoring
- Failure Recovery
- Model Version Management

## Running Locally

### Docker Demo (Simulated Mode)

```bash
docker compose up -d --build
```

Dashboard: http://127.0.0.1:8081

### Real LLM Mode

Requires Python 3.11, Node.js, Ollama, project dependencies
and the two supported local models.

Backend (PowerShell):

```powershell
$env:PROVIDER_MODE="ollama"
$env:OLLAMA_ENABLED_MODELS="intelliroute-lite,intelliroute-balanced"

python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
```

Frontend:

```powershell
cd frontend
npm.cmd run dev
```

Dashboard: http://127.0.0.1:5174

API Documentation: http://127.0.0.1:8001/docs

## Running the Real Benchmark

With Ollama running and the supported models installed:

```powershell
python -m benchmarks.run_real_benchmark
```

## Testing

```powershell
python -m pytest -q
```

Latest verified backend test results:

- 262 tests passed
- 0 failed tests
- 2 dependency deprecation warnings

Frontend lint and production build have also passed.

## Practical Applications

- Enterprise AI assistants
- Multi-model AI applications
- AI infrastructure monitoring
- LLM performance benchmarking
- Cost-aware AI service management
- Reliable AI application development

## Current Limitations

- Model version activation and rollback are simulated.
- Real benchmarking currently covers two small local models.
- Evaluation quality is based on heuristic scoring.
- Runtime statistics are aggregated per model.
- Question-answering evaluation performance needs improvement.
- The application is a local development prototype.
- Production authentication and public cloud deployment
  are not implemented.

## Future Enhancements

- Real model version deployment and rollback
- Larger evaluation datasets
- Semantic and execution-based evaluation
- Additional LLM provider integrations
- Production authentication
- Kubernetes orchestration
- Cloud deployment and continuous delivery
