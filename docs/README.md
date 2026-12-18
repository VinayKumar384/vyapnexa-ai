# Vyapnexa AI documentation

## Core principle

SQL and tested Python calculate every number. The AI agent only calls tested metric tools and explains the results. It never writes SQL or touches the database directly.

## Architecture decisions

| Decision | Choice | Why |
| --- | --- | --- |
| Deployment shape | Modular monolith (one FastAPI service) | Simple to build, test and host for free |
| Client | One React PWA | Same code on laptop and phone, no app-store fees |
| Database | PostgreSQL + Alembic migrations | Row-level security, free hosting on Neon or Supabase |
| AI access to data | Tested metric tools only | Accurate numbers, safe for small models |
| LLM | Pluggable: Ollama, Gemini or Groq | Local development offline, public demo still has AI |

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/health` | API status and database connectivity |
| POST | `/api/v1/datasets/upload` | Upload a .csv or .xlsx file and run the pipeline (max 5 MB, 50,000 rows) |
| POST | `/api/v1/datasets/demo` | Load the built-in demo shop; repeat calls return the same run |
| GET | `/api/v1/runs` | Recent pipeline runs, newest first |
| GET | `/api/v1/runs/{id}` | One run: counts, quality score, reasons, column mapping |
| GET | `/api/v1/runs/{id}/removed` | Rows the run removed (rejected or duplicate), with original values; filter with `?reason=` |

| GET | `/api/v1/metrics/overview` | KPIs with previous-period comparison, daily trend, top products, categories; `?start=&end=` (ISO dates, clamped to the data) |
| GET | `/api/v1/metrics/evidence` | "Show your work" for `?metric=revenue\|orders\|units\|aov`: definition, formula, rows used, an independent recomputation from raw rows, and the largest source lines |
| POST | `/api/v1/assistant/ask` | `{"question": "..."}` returns the answer, whether every number was verified, and the tool calls used ("Show your work") |

Interactive docs: http://localhost:8000/docs when the backend is running.

## Git workflow

- `main` is always deployable
- Work on `feature/<name>` or `fix/<name>` branches, merged by pull request after CI passes
- Conventional commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`

## Pipeline reason codes

| Code | Meaning |
| --- | --- |
| `duplicate` | Identical order line seen earlier in the file; first copy kept |
| `already_loaded` | The same line (order, date, product, quantity, price) was loaded from an earlier file; not counted twice |
| `invalid_date`, `missing_date`, `future_date` | Date unreadable, empty, or after today |
| `missing_product`, `missing_order_id` | Required text empty |
| `missing_quantity`, `invalid_quantity`, `quantity_not_positive` | Quantity empty, not a number, or zero or less |
| `missing_unit_price`, `invalid_unit_price`, `negative_price` | Price empty, not a number, or below zero |

A row that breaks several rules is reported once, for the first rule in the order: invoice, date, product, quantity, price.

## Database tables (Phase 2)

`organizations`, `datasets` (one per uploaded file), `ingestion_runs` (one per pipeline execution, with counts and score), `rejected_records` (every removed row, including duplicates, with original values), `sales_transactions` (gold layer, with `source_row` lineage).

Quality results live as columns on `ingestion_runs` (`quality_score`, `reason_counts`) rather than in a separate table.

## Metric definitions

| Metric | Formula |
| --- | --- |
| Revenue | `SUM(line_total)` where `line_total = quantity x unit_price` |
| Orders | `COUNT(DISTINCT order_id)` |
| Units sold | `SUM(quantity)` |
| Average order value | `SUM(line_total) / COUNT(DISTINCT order_id)` |

The previous period is the same number of days ending the day before the selected start. It is shown only when that period has data. All queries live in `backend/app/metrics/queries.py` and are tested against hand-calculated numbers in `backend/tests/test_metrics.py`.

## Assistant design

- `app/assistant/tools.py` holds the five tools. Arguments are validated; problems are returned to the model as `{"error": ...}` instead of crashing.
- `app/assistant/agent.py` runs a bounded loop (default 4 steps): model, tool calls, results back to the model, final text.
- `app/assistant/verify.py` extracts every number from the answer and requires it to appear in the question, the tool arguments or the tool results (rounding to the decimals shown is allowed; dates, rank numbers and digits inside product names are allowed).
- `app/assistant/gemini.py` and `fake_llm.py` implement the same small `LLM` protocol, so a provider is one file. Gemini content parts, including thought signatures and call ids, are replayed unchanged as the API requires.
- The Gemini adapter is tested against mocked HTTP responses in the documented shape. It has not been run against the live API in CI.
