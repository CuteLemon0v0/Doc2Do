# D₂ · Doc2Do

**From Docs to Done.**

Doc2Do is a local-first, open-source AI workspace for turning technical documents into evidence-linked workflows and human-controlled tasks.

The Markdown workflow supports local import and line-level evidence, model request previews, draft workflow generation, human review, and a persistent manual checklist.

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

## Generate a workflow from Markdown

1. In the repository root `.env`, set `LLM_BASE_URL` to your OpenAI-compatible API base URL (for example, `http://localhost:1234/v1` for a model running on the same host as the API). Doc2Do appends `/chat/completions`. With Docker Desktop, use `host.docker.internal` for a server on the host.
2. Set `LLM_MODEL` to a model that supports JSON output mode. Set `LLM_API_KEY` if the provider requires it. Restart the backend after changes. For Docker Compose, run `docker compose up -d --force-recreate backend` so it reloads the environment.
3. Create a workspace and upload a UTF-8 Markdown file such as the [example Docker deployment guide](examples/docker-deployment/docker-deployment.md). Use **Test model connection** to send a sample message.
4. Select the blocks the model needs, then choose **Preview request**. Review the endpoint, model, and outgoing payload. **Send & generate** authorizes that request once. Each preview expires after 15 minutes. Its selected source input is limited to 500 blocks and 64 KiB.
5. Inspect the draft canvas and compare citations with the original blocks. Edit step text as needed and acknowledge the steps marked for review. Edits keep the original excerpts and flag them for review against the new text.
6. **Confirm & create checklist** creates checkboxes from task and check nodes. Use the decision outcomes and prerequisites to choose which steps apply. Save check marks as you work and reopen saved versions from the workspace sidebar.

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

Run the five built-in [Markdown evaluation samples](backend/tests/fixtures/markdown_eval/README.md) against a configured model with `python -m scripts.evaluate_markdown` from `backend/` while the API is up.

See [Architecture](docs/architecture.md), [Workflow contract](docs/workflow-schema.md), [API contracts](docs/api-contract.md), [Phase 1 plan](docs/phase-1-plan.md), and the [Phase 0 file inventory](docs/phase-0-files.md).
