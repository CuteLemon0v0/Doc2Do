.PHONY: install dev backend frontend test test-backend test-frontend lint schema docker-up docker-down

install:
	cd backend && python -m pip install -e ".[dev]"
	cd frontend && pnpm install

dev:
	docker compose up --build

backend:
	cd backend && uvicorn app.main:app --reload

frontend:
	cd frontend && pnpm dev

test: test-backend test-frontend

test-backend:
	cd backend && pytest

test-frontend:
	cd frontend && pnpm test

lint:
	cd backend && ruff check app tests
	cd frontend && pnpm lint

schema:
	cd backend && python scripts/export_workflow_schema.py

docker-up:
	docker compose up --build

docker-down:
	docker compose down
