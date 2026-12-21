# Nifty Portfolio Optimizer

> Mean-variance portfolio optimization for the **Nifty 50** universe — production-grade, full-stack, deployed.

[![CI](https://github.com/Vikas9892/nifty-portfolio-optimizer/actions/workflows/ci.yml/badge.svg)](https://github.com/Vikas9892/nifty-portfolio-optimizer/actions/workflows/ci.yml)
[![CD](https://github.com/Vikas9892/nifty-portfolio-optimizer/actions/workflows/deploy.yml/badge.svg)](https://github.com/Vikas9892/nifty-portfolio-optimizer/actions/workflows/deploy.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)](backend/Dockerfile)
[![Node](https://img.shields.io/badge/node-20-blue)](frontend/package.json)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

---

## Live Demo

| Service | URL |
|---|---|
| **Frontend** | [https://nifty-portfolio-optimizer-vxky.vercel.app](https://nifty-portfolio-optimizer-vxky.vercel.app) |
| **Backend API** | [https://nifty-optimizer-api.onrender.com](https://nifty-optimizer-api.onrender.com) |
| **Swagger / OpenAPI** | [https://nifty-optimizer-api.onrender.com/docs](https://nifty-optimizer-api.onrender.com/docs) |
| **ReDoc** | [https://nifty-optimizer-api.onrender.com/redoc](https://nifty-optimizer-api.onrender.com/redoc) |
| **Prometheus / Grafana** | Run locally via Docker — see [Local Demo](#local-demo) |

---

## Local Demo

Run locally with Docker (see [Quick Start](#quick-start-docker)):

| Service | URL |
|---|---|
| **Frontend** | [http://localhost:3000](http://localhost:3000) |
| **Backend API** | [http://localhost:8000](http://localhost:8000) |
| **Swagger / OpenAPI** | [http://localhost:8000/docs](http://localhost:8000/docs) |
| **ReDoc** | [http://localhost:8000/redoc](http://localhost:8000/redoc) |
| **Prometheus** | [http://localhost:9090](http://localhost:9090) |
| **Grafana** | [http://localhost:3001](http://localhost:3001) |

---

## What It Does

Given a user-selected basket of Nifty 50 stocks and a date range, the optimizer:

1. Fetches OHLCV history from Yahoo Finance (Redis-cached, 24h TTL)
2. Estimates expected returns and the covariance matrix
3. Solves the **max-Sharpe** mean-variance optimization via PyPortfolioOpt + CVXPY
4. Returns portfolio weights, Sharpe ratio, expected return, and volatility
5. Overlays the result on a Monte Carlo efficient frontier (10k simulations)
6. Benchmarks realized performance against the Nifty 50 index

All optimization runs are **async** (Redis queue → RQ worker) so the API responds in < 50ms regardless of portfolio size.

---

## Architecture

```
 Browser / Mobile
      │ HTTPS
      ▼
  Nginx (TLS, static serving)
      │ /api/*
      ▼
 FastAPI (ASGI · Uvicorn · Python 3.11)
   Auth ─ Portfolio ─ Market ─ Jobs ─ SRE
      │               │              │
  bcrypt          Services      Redis
  JWT HS256    + Repositories  ├── Cache (24h TTL)
  refresh tok   SQLAlchemy     ├── Job Queue (RQ)
                Core            ├── Feature Flags
      │               │         ├── Distributed Lock
      ▼               ▼         └── Dead Letter Queue
 PostgreSQL      RQ Workers
   (prod)      ┌──────────────┐
 SQLite (dev)  │ PyPfOpt      │──→ Yahoo Finance
               │ EfficientFr. │    (Circuit Breaker)
               │ max_sharpe() │
               └──────────────┘
                       │
              APScheduler (market refresh · 15 min)
                       │
              Prometheus + Grafana + Alertmanager
```

Full diagrams, sequence flows, and LLD: **[docs/system_design.md](docs/system_design.md)**

---

## Tech Stack

**Backend**

| | |
|---|---|
| Framework | FastAPI 0.111 + Uvicorn (ASGI) |
| Language | Python 3.11 |
| Database | PostgreSQL 16 (prod) · SQLite (dev) |
| ORM | SQLAlchemy Core (no ORM, raw expressions) |
| Queue | Redis + RQ (async job processing) |
| Cache | Redis cache-aside, 24h TTL |
| Auth | JWT HS256 (python-jose) + bcrypt |
| Optimizer | PyPortfolioOpt + CVXPY + NumPy |
| Data | yfinance (Yahoo Finance) |
| Observability | Prometheus · Grafana · Alertmanager |
| Scheduler | APScheduler + Redis distributed lock |
| Resilience | Circuit breaker · Feature flags · DLQ |

**Frontend**

| | |
|---|---|
| Framework | React 18 + TypeScript |
| Build | Vite 5 |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Icons | Lucide React |
| HTTP | Axios (with JWT refresh interceptor) |
| Testing | Vitest + Testing Library |

**Infrastructure**

| | |
|---|---|
| Container | Docker + Docker Compose |
| Proxy | Nginx |
| CI | GitHub Actions (lint → test → build → deploy) |
| Backend deploy | Render (free tier) |
| Database (prod) | Neon PostgreSQL (free tier) |
| Frontend deploy | Vercel |
| Images | GitHub Container Registry (GHCR) |

---

## Quick Start (Docker)

```bash
git clone https://github.com/Vikas9892/nifty-portfolio-optimizer.git
cd nifty-portfolio-optimizer
cp .env.example .env        # review defaults — works out of the box for local dev
docker compose up --build
```

Open **http://localhost:3000** — register an account and optimize your first portfolio.

| Service | Local URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| Swagger docs | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3001 (admin/admin) |
| Alertmanager | http://localhost:9093 |

---

## Environment Variables

| Name | Purpose | Default |
|---|---|---|
| `ENVIRONMENT` | `development`, `test` or `production` | `development` |
| `JWT_SECRET_KEY` | Signs tokens. Production refuses placeholder values | placeholder |
| `DATABASE_URL` | SQLite or PostgreSQL connection string | `sqlite:///data/portfolio.db` |
| `REDIS_URL` | Cache and job queue (optional) | empty |
| `CORS_ORIGINS` | Allowed frontend origins | localhost |
| `SCHEDULER_ENABLED` | Daily market data refresh | `true` |
| `LOG_FORMAT` | `text` or `json` | `text` |
| `VITE_API_URL` | API address, read at frontend build time | see `frontend/.env.example` |

All settings are in `backend/app/core/config.py`.

The Streamlit app (`app.py`, `src/`, root `config.py`) is the original version, kept for reference.

---

## Folder Structure

```
nifty-portfolio-optimizer/
├── backend/
│   ├── app/
│   │   ├── core/           # Settings, DI, security helpers
│   │   ├── middleware/     # Correlation ID, request logging
│   │   ├── models/         # SQLAlchemy table definitions
│   │   ├── repositories/   # All SQL (UserRepo, PortfolioRepo, JobRepo)
│   │   ├── routers/        # HTTP route handlers (thin — no logic)
│   │   ├── schemas/        # Pydantic request / response DTOs
│   │   ├── services/       # Business logic (Auth, Portfolio, Cache, DLQ…)
│   │   ├── utils/          # Logger, retry + circuit breaker
│   │   └── workers/        # RQ background task functions
│   ├── Dockerfile
│   └── main.py             # App factory, middleware, router wiring
├── frontend/
│   ├── src/
│   │   ├── components/     # UI components (charts, layout, auth)
│   │   ├── context/        # AuthContext, PortfolioContext
│   │   ├── hooks/          # useAuth, useOptimize, useJobPoller
│   │   ├── pages/          # Login, Dashboard, Optimize, History, Admin
│   │   └── services/       # Axios API clients
│   └── Dockerfile
├── docs/
│   ├── system_design.md        # Architecture + 8 sequence diagrams
│   ├── low_level_design.md     # 12 design patterns with WHY
│   ├── design_decisions.md     # 11 ADRs (FastAPI, Redis, JWT…)
│   ├── benchmarks.md           # Real latency numbers
│   ├── evolution.md            # v1 script → v10 distributed system
│   ├── production_checklist.md # 50-point deploy gate
│   └── decisions/              # Individual ADR files
├── tests/                  # pytest suite
├── scripts/
│   ├── benchmark.py        # Latency benchmarks (run: python scripts/benchmark.py)
│   ├── chaos_test.sh       # Smoke + fault injection tests
│   └── entrypoint.sh       # Docker entrypoint
├── alertmanager/           # Prometheus alert rules + routing
├── grafana/                # Dashboard JSON provisioning
├── nginx/                  # nginx.conf
├── docker-compose.yml      # Full local stack (9 services)
├── docker-compose.prod.yml # Production overrides
├── render.yaml             # Render backend deployment config (active)
└── vercel.json             # Vercel frontend deployment config
```

---

## API Reference

Full interactive docs at `/docs` (Swagger) or `/redoc`.

**Authentication**

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Create account |
| `POST` | `/api/v1/auth/login` | Get access + refresh tokens |
| `POST` | `/api/v1/auth/refresh` | Rotate tokens |
| `GET` | `/api/v1/auth/me` | Current user profile |

**Portfolio**

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/portfolio/optimize` | Enqueue optimization job → 202 `{job_id}` |
| `GET` | `/api/v1/portfolio/` | List saved portfolios |
| `POST` | `/api/v1/portfolio/save` | Save a completed optimization |
| `DELETE` | `/api/v1/portfolio/{id}` | Delete a portfolio |

**Jobs**

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/jobs/{id}` | Poll job status: `pending → running → completed` |

**SRE / Admin**

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/sre/circuit-breakers` | All breaker states |
| `GET/PUT` | `/api/v1/sre/feature-flags/{flag}` | Read / toggle feature flag |
| `GET` | `/api/v1/sre/dlq` | Dead letter queue contents |
| `POST` | `/api/v1/sre/dlq/{id}/retry` | Re-queue a failed job |

**Observability**

| Path | Description |
|---|---|
| `GET /health` | Liveness probe |
| `GET /ready` | Readiness probe (checks DB + Redis) |
| `GET /metrics` | Prometheus metrics |

---

## Testing

```bash
# Run all tests with coverage
python -m pytest --cov=backend/app --cov-fail-under=80 -q

# Run specific test file
python -m pytest tests/test_auth.py -v

# Frontend tests
cd frontend && npm run test:coverage
```

| | |
|---|---|
| Backend tests | 163 passing |
| Backend coverage | 81.7% |
| Python versions | 3.11, 3.12 (matrix CI) |
| Frontend tests | Vitest + Testing Library |

---

## Deploy to Production

Two websites, ~5 minutes total. No CLI needed.

### Step 1 — Database on Neon (free)

1. Go to **[neon.tech](https://neon.tech)** → **Login with GitHub**
2. **Create project** → region **AWS ap-southeast-1 (Singapore)**
3. Copy the **connection string** (`postgresql://…@ep-….neon.tech/neondb?sslmode=require`)

### Step 2 — Backend on Render (free)

1. Go to **[dashboard.render.com/blueprints](https://dashboard.render.com/blueprints)** → **Login with GitHub**
2. **New Blueprint Instance** → select `nifty-portfolio-optimizer` — Render reads `render.yaml`
3. When prompted, fill in the two variables it can't infer:

   | Variable | Value |
   |---|---|
   | `DATABASE_URL` | *(paste the Neon connection string from Step 1)* |
   | `CORS_ORIGINS` | `https://nifty-portfolio-optimizer-vxky.vercel.app` |

   Everything else (`JWT_SECRET_KEY`, `ENVIRONMENT`, `WORKERS`, `LOG_FORMAT`) is set by `render.yaml`.

4. **Apply**. The first Docker build takes 5–10 min → you get `https://nifty-optimizer-api.onrender.com`

Full walkthrough, including free-tier caveats: **[docs/RENDER_DEPLOY.md](docs/RENDER_DEPLOY.md)**

### Step 3 — Frontend on Vercel (free)

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/Vikas9892/nifty-portfolio-optimizer&root=frontend)

Or manually:

1. Go to **[vercel.com](https://vercel.com)** → **Login with GitHub**
2. **Add New Project** → Import `nifty-portfolio-optimizer`
3. Set **Root Directory** = `frontend`
4. Under **Environment Variables** add:

   | Variable | Value |
   |---|---|
   | `VITE_API_URL` | *(paste your Render URL from Step 2)* |

5. Click **Deploy** → Vercel gives you `https://nifty-portfolio-optimizer-vxky.vercel.app`

### Step 4 — Enable CI auto-deploy (optional)

Render already redeploys on every push to `main` (`autoDeploy: true` in `render.yaml`),
so this step is only needed for the Vercel side and the smoke test.

Go to **GitHub repo → Settings → Secrets and variables → Actions** and add:

| Secret | Where to find it |
|---|---|
| `VERCEL_TOKEN` | Vercel → Settings → Tokens → **Create** |
| `VERCEL_ORG_ID` | Vercel → Settings → General → **Team ID** |
| `VERCEL_PROJECT_ID` | Vercel → Project → Settings → **Project ID** |
| `RENDER_DEPLOY_HOOK` | *(optional)* Render → service → Settings → **Deploy Hook** — only if you set `autoDeploy: false` |

Go to **Settings → Variables → Actions** and add:

| Variable | Value |
|---|---|
| `BACKEND_URL` | Your Render URL |
| `VITE_API_URL` | Your Render URL |

After this, every `git push main` triggers: lint → tests → Docker build → Render deploy → Vercel deploy → smoke test.

> **Free-tier note:** the Render instance sleeps after 15 min idle, so the first
> request after a quiet period takes ~50 s. See [docs/RENDER_DEPLOY.md](docs/RENDER_DEPLOY.md).

---

## Documentation

| Doc | What's inside |
|---|---|
| [System Design](docs/system_design.md) | HLD, request flows, 8 sequence diagrams |
| [Low-Level Design](docs/low_level_design.md) | 12 patterns (Repository, Strategy, Circuit Breaker…) |
| [Design Decisions](docs/design_decisions.md) | 11 ADRs with Problem / Alternatives / Tradeoffs |
| [Benchmarks](docs/benchmarks.md) | Real latency: 0.022ms JWT, 20ms optimizer, 265ms bcrypt |
| [Evolution](docs/evolution.md) | v1 script → v10 distributed system |
| [Production Checklist](docs/production_checklist.md) | 50-point deploy gate |
| [API Reference](docs/api.md) | Request/response schemas |
| [Reliability](docs/reliability.md) | SLOs, DLQ runbook, circuit breaker policy |
| [Load Testing](docs/load_testing.md) | Locust results at 10–1000 concurrent users |
| [Capacity Planning](docs/capacity_planning.md) | Resource projections |
| [Disaster Recovery](docs/disaster_recovery.md) | RTO/RPO, restore runbook |
| [Security Audit](docs/security_audit.md) | OWASP checklist, threat model |

---

## Mathematical Foundation

**Objective**: maximize the Sharpe ratio

```
maximize   (w′μ − r_f) / √(w′Σw)

subject to  Σwᵢ = 1
            0 ≤ wᵢ ≤ w_max  ∀i
```

- `w` — weight vector (decision variable)
- `μ` — annualized expected returns (`mean_daily × 252`)
- `Σ` — sample covariance matrix (`× 252`)
- `r_f` — risk-free rate (default 5%)
- `w_max` — position cap (default 30%)

PyPortfolioOpt transforms this quasi-convex problem into an equivalent convex QP solved via CVXPY. A 10,000-portfolio Monte Carlo simulation validates the result against the feasible set.

**Stock universe**: Full Nifty 50 across 14 sectors (IT, Banking, Financial Services, Energy, FMCG, Pharma, Auto, Metals, Cement, Infra, Telecom, Consumer, Healthcare, Agro).

---

## License

MIT — see [LICENSE](LICENSE).
