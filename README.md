# D₂ · Doc2Do

**From Docs to Done.**

Doc2Do is a local-first, open-source AI workspace for turning technical documents into evidence-linked workflows and human-controlled tasks.

The first Phase 1 slice supports creating a workspace, uploading UTF-8 Markdown, and reopening its saved source blocks with section names and line ranges. Workflow generation and the other document formats are upcoming.

## Repository layout

- `frontend/` — React, TypeScript, Vite, Tailwind, React Flow, and Zustand.
- `backend/` — FastAPI, Pydantic v2, SQLAlchemy, Alembic, and provider/parser contracts.
- `docs/` — architecture, Workflow JSON Schema, API notes, and the Phase 1 plan.
- `examples/` — explicitly labelled example inputs for future integration tests.
- `sites/` — the separate high-fidelity product prototype; it is not the production application.

## Quick start with Docker

1. Copy `.env.example` to `.env`.
2. Run `docker compose up --build`. The backend runs the initial migration after PostgreSQL reports healthy.
3. Open the frontend at <http://localhost:5173> and API docs at <http://localhost:8000/docs>.

Markdown processing starts without an LLM key. Compose publishes the service ports on loopback only. If you customize database credentials with URL-reserved characters, supply a URL-encoded `DATABASE_URL` that uses the `postgres` service hostname.

Open **Open workspace**, create a workspace, and upload the [example Docker deployment guide](examples/docker-deployment/docker-deployment.md). Select the saved document from the sidebar to reopen its evidence blocks.

## Local development

Requirements:

- Python 3.12+
- Node.js 22+
- pnpm 11.25.0
- PostgreSQL for workspace and document persistence. Local smoke testing can use SQLite with the backend's development dependencies.

Backend:

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

For a local SQLite smoke run on Windows, set `$env:DATABASE_URL = 'sqlite+aiosqlite:///./.venv/doc2do.db'` in the backend PowerShell terminal before running the migration and Uvicorn. This stores the smoke database inside the local virtual environment.

## Verification

From `backend/`, run `python -m pytest`, `python -m ruff check app tests migrations scripts`, and `python -m alembic upgrade head --sql` to inspect the PostgreSQL migration SQL. To apply the migration, configure `DATABASE_URL` and run `python -m alembic upgrade head`.

From `frontend/`, run `pnpm test`, `pnpm lint`, and `pnpm build`. The Vite development server proxies `/api` to the local FastAPI service.

See [Architecture](docs/architecture.md), [Workflow contract](docs/workflow-schema.md), [API contracts](docs/api-contract.md), [Phase 1 plan](docs/phase-1-plan.md), and the [Phase 0 file inventory](docs/phase-0-files.md).
