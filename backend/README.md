# Doc2Do backend

The backend is a FastAPI modular monolith. It serves workspace and Markdown document endpoints alongside the health and metadata endpoints. Parsed blocks and source text are persisted in the existing document table. LLM integration will use the existing provider and workflow contracts.

Run `alembic upgrade head` before starting the API against PostgreSQL.
