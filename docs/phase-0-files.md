# Phase 0 file inventory

Phase 0 adds 90 repository files. The prior FlowPilot prototype lives in `sites/`.

## Root

- `.dockerignore`
- `.editorconfig`
- `.env.example`
- `.gitignore`
- `LICENSE`
- `Makefile`
- `README.md`
- `docker-compose.yml`

## Backend

- `backend/.dockerignore`
- `backend/Dockerfile`
- `backend/README.md`
- `backend/alembic.ini`
- `backend/app/__init__.py`
- `backend/app/ai/__init__.py`
- `backend/app/ai/provider.py`
- `backend/app/api/__init__.py`
- `backend/app/api/router.py`
- `backend/app/api/routes/__init__.py`
- `backend/app/api/routes/health.py`
- `backend/app/api/routes/meta.py`
- `backend/app/copilot/__init__.py`
- `backend/app/core/__init__.py`
- `backend/app/core/config.py`
- `backend/app/core/logging.py`
- `backend/app/database/__init__.py`
- `backend/app/database/base.py`
- `backend/app/database/models.py`
- `backend/app/database/session.py`
- `backend/app/document/__init__.py`
- `backend/app/document/parsers/__init__.py`
- `backend/app/document/parsers/base.py`
- `backend/app/export/__init__.py`
- `backend/app/main.py`
- `backend/app/schemas/__init__.py`
- `backend/app/schemas/document.py`
- `backend/app/schemas/task.py`
- `backend/app/schemas/workflow.py`
- `backend/app/schemas/workspace.py`
- `backend/app/task/__init__.py`
- `backend/app/workflow/__init__.py`
- `backend/app/workflow/generator.py`
- `backend/migrations/env.py`
- `backend/migrations/script.py.mako`
- `backend/migrations/versions/20261218_0001_initial_schema.py`
- `backend/pyproject.toml`
- `backend/scripts/export_workflow_schema.py`
- `backend/tests/conftest.py`
- `backend/tests/test_config.py`
- `backend/tests/test_health.py`
- `backend/tests/test_migration.py`
- `backend/tests/test_workflow_schema.py`

## Frontend

- `frontend/.dockerignore`
- `frontend/Dockerfile`
- `frontend/components.json`
- `frontend/eslint.config.js`
- `frontend/index.html`
- `frontend/package.json`
- `frontend/pnpm-lock.yaml`
- `frontend/pnpm-workspace.yaml`
- `frontend/postcss.config.js`
- `frontend/src/App.test.tsx`
- `frontend/src/App.tsx`
- `frontend/src/components/Brand/Logo.tsx`
- `frontend/src/components/ui/button.tsx`
- `frontend/src/lib/utils.ts`
- `frontend/src/main.tsx`
- `frontend/src/pages/Home/HomePage.tsx`
- `frontend/src/pages/Workspace/WorkspacePage.tsx`
- `frontend/src/services/api.ts`
- `frontend/src/stores/workspace.ts`
- `frontend/src/styles.css`
- `frontend/src/test/setup.ts`
- `frontend/src/types/workflow.ts`
- `frontend/src/vite-env.d.ts`
- `frontend/tailwind.config.ts`
- `frontend/tsconfig.app.json`
- `frontend/tsconfig.json`
- `frontend/tsconfig.node.json`
- `frontend/vite.config.ts`
- `frontend/vitest.config.ts`

## Documentation and examples

- `docs/api-contract.md`
- `docs/architecture.md`
- `docs/phase-0-files.md`
- `docs/phase-1-plan.md`
- `docs/schemas/workflow.schema.json`
- `docs/workflow-schema.md`
- `examples/README.md`
- `examples/api-testing/README.md`
- `examples/docker-deployment/README.md`
- `examples/linux-troubleshooting/README.md`
