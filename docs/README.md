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

Interactive docs: http://localhost:8000/docs when the backend is running.

## Git workflow

- `main` is always deployable
- Work on `feature/<name>` or `fix/<name>` branches, merged by pull request after CI passes
- Conventional commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`
