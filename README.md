# Vyapnexa AI

**Agentic Business Intelligence & Data Quality Platform**
_Every number verified. Every insight explained._

Vyapnexa AI (say "vyaap-NEX-uh") turns messy sales and inventory spreadsheets from small businesses into validated data, dashboards and AI answers. SQL and tested Python calculate every number. The AI only explains them.

![Status](https://img.shields.io/badge/phase-1%20foundation-0f3d3e) ![License](https://img.shields.io/badge/license-MIT-blue)

| Laptop | Phone |
| --- | --- |
| ![Laptop](docs/screenshots/desktop.png) | ![Phone](docs/screenshots/mobile.png) |

## Architecture

```
React PWA (laptop · Android · iPhone)
        │  REST /api/v1
FastAPI backend  ── auth, organization scoping
   ├── Data pipeline   bronze → silver → gold, Pandera validation   (Phase 2)
   ├── Metric tools    tested KPI functions                        (Phase 3)
   └── AI agent        LangGraph, calls metric tools only          (Phase 4)
        │                         │
   PostgreSQL               LLM provider: Ollama · Gemini · Groq
```

The full blueprint is in [`docs/`](docs/).

## Tech stack (all free)

| Layer | Tools |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, PWA, TanStack Query |
| Backend | FastAPI, SQLAlchemy 2, Alembic, Pydantic |
| Database | PostgreSQL 16 |
| Quality | Pytest, Vitest, Ruff, mypy, oxlint, GitHub Actions |

## Run it locally

**You need:** Git, Python 3.12+, Node.js 22, and PostgreSQL 16 (or Docker Desktop).

### 1. Database

With Docker:

```bash
docker compose up -d db
```

Without Docker, install PostgreSQL and create a user `vyapnexa` with password `vyapnexa` and a database `vyapnexa`.

### 2. Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:  .\.venv\Scripts\Activate.ps1
# macOS / Linux:       source .venv/bin/activate
pip install -e ".[dev]"
copy ..\.env.example .env      # macOS / Linux: cp ../.env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to see the API.

### 3. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The badge at the top right should say **Backend and database connected**.

**On your phone:** connect to the same Wi-Fi, run `npm run dev`, and open the `Network:` address Vite prints (for example `http://192.168.1.5:5173`).

## Checks

```bash
# backend
ruff check . && mypy app && pytest

# frontend
npm run lint && npm run typecheck && npm test && npm run build
```

GitHub Actions runs all of these on every push and pull request.

## Roadmap

- [x] **Phase 1, foundation:** PWA shell, FastAPI, PostgreSQL, health check, CI
- [ ] **Phase 2, data engineering:** CSV/Excel upload, bronze/silver/gold layers, data quality score
- [ ] **Phase 3, business intelligence:** KPIs, trends, dashboards
- [ ] **Phase 4, AI assistant:** metric tools, "Show your work", pluggable LLM
- [ ] **Phase 5, evaluation:** 50-question accuracy suite in CI
- [ ] **Phase 6, deployment:** live demo with sample data

## License

MIT
