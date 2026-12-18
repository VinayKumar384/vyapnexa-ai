# Vyapnexa AI

**Agentic Business Intelligence & Data Quality Platform**
_Every number verified. Every insight explained._

Vyapnexa AI (say "vyaap-NEX-uh") turns messy sales and inventory spreadsheets from small businesses into validated data, dashboards and AI answers. SQL and tested Python calculate every number. The AI only explains them.

![Status](https://img.shields.io/badge/phase-3%20dashboards-0f3d3e) ![License](https://img.shields.io/badge/license-MIT-blue)

![Dashboard on a laptop](docs/screenshots/dashboard.png)

![Data quality report on a laptop](docs/screenshots/data-quality.png)

| Dashboard (phone) | Data quality (phone) |
| --- | --- |
| ![Dashboard on a phone](docs/screenshots/dashboard-mobile.png) | ![Data quality on a phone](docs/screenshots/data-quality-mobile.png) |

## Architecture

```
React PWA (laptop · Android · iPhone)
        │  REST /api/v1
FastAPI backend  ── auth, organization scoping
   ├── Data pipeline   bronze → silver → gold, Pandera validation   (done)
   ├── Metric tools    tested KPI functions                        (Phase 3)
   └── AI agent        LangGraph, calls metric tools only          (Phase 4)
        │                         │
   PostgreSQL               LLM provider: Ollama · Gemini · Groq
```

The full blueprint is in [`docs/`](docs/).

## The data pipeline

Upload a CSV or Excel file and every row is accounted for:

```
3,082 rows in  →  60 duplicates removed  →  44 rejected  →  2,978 clean rows   (score 96.6)
```

1. **Bronze:** the original file is stored untouched, with its SHA-256 checksum. Uploading the same file twice is refused, so numbers are never double counted.
2. **Silver:** column names are standardized (`Invoice No`, `Bill No` and `order_id` all work), dates are read day-first as in India, and `₹540` or `1,299` become numbers.
3. **Validation:** rules are declared as a [Pandera](https://pandera.readthedocs.io) schema. Each bad row gets one plain-language reason, such as invalid date, zero quantity or missing product.
4. **Gold:** only clean rows reach `sales_transactions`, each with the line number it came from in the original file.

The **quality score** is the share of received rows that came out clean: `100 × clean rows ÷ rows received`.

**Tested against ground truth.** `backend/scripts/generate_sample_data.py` builds a demo shop with a known number of injected errors. The tests check that the pipeline finds exactly those, no more and no fewer.

## Tech stack (all free)

| Layer | Tools |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, PWA, TanStack Query |
| Backend | FastAPI, SQLAlchemy 2, Alembic, Pydantic, pandas, Pandera |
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
- [x] **Phase 2, data engineering:** CSV/Excel upload, bronze/silver/gold layers, data quality score
- [x] **Phase 3, business intelligence:** KPIs, trends, dashboards, date filter, "Show your work", overlap-safe uploads
- [ ] **Phase 4, AI assistant:** metric tools, "Show your work", pluggable LLM
- [ ] **Phase 5, evaluation:** 50-question accuracy suite in CI
- [ ] **Phase 6, deployment:** live demo with sample data

## Known limitations

- **No login yet.** Everyone shares one demo workspace. Every query already filters by `organization_id`, so adding users later only changes how the workspace is chosen.
- **Overlap is matched exactly.** A line is skipped as "already uploaded" only when order ID, date, product, quantity and price all match a line loaded earlier. A corrected export with a changed price is loaded as new.
- **Uploaded files live on local disk.** That is fine locally and in Docker (a volume is mounted), but free hosts wipe disk on restart.

## License

MIT
