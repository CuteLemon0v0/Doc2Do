# Doc2Do backend

The FastAPI backend stores Markdown source blocks, prepares model request previews, validates generated workflow drafts, and saves human confirmations and checklist state. Configure the OpenAI-compatible model in the repository root `.env` using the [setup instructions](../README.md#generate-a-workflow-from-markdown).

Run `alembic upgrade head` before starting the API against PostgreSQL.
