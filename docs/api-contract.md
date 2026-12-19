# API contract notes

FastAPI publishes the executable OpenAPI contract at `/openapi.json` and Swagger UI at `/docs`.

## Phase 0 endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | process health and version |
| `GET` | `/api/meta` | honest capability state for the frontend |

## Phase 1 Markdown endpoints

| Method | Path | Result |
| --- | --- | --- |
| `POST` | `/api/workspaces` | Create from `WorkspaceCreate`; return `201` and `WorkspaceRead` |
| `GET` | `/api/workspaces` | List workspaces, most recently updated first |
| `GET` | `/api/workspaces/{id}` | Read one workspace |
| `PATCH` | `/api/workspaces/{id}` | Rename using a JSON `name` field |
| `POST` | `/api/workspaces/{id}/documents` | Upload one multipart `file`; return `201` and the saved source blocks |
| `GET` | `/api/workspaces/{id}/documents` | List saved document summaries |
| `GET` | `/api/workspaces/{id}/documents/{document_id}` | Read a saved document and its parsed blocks |

Markdown blocks carry an ID scoped to their document. Their location includes the heading path and inclusive one-based line range. An unreadable file returns `422`, another file format returns `415`, and a file over the configured limit returns `413`. Application errors use `{"error":{"code":"...","message":"..."}}`.

## Planned v0.1 endpoints

These endpoints are intentionally not registered until their business logic exists. This avoids presenting `501` placeholders as working features.

| Method | Path | Phase |
| --- | --- | --- |
| `POST` | `/api/workspaces/{id}/workflows/generate` | 1 |
| `GET` | `/api/workflows/{id}` | 2 |
| `PUT` | `/api/workflows/{id}` | 2 |
| `POST` | `/api/tasks/{id}/complete` | 3 |
| `POST` | `/api/tasks/{id}/fail` | 3 |
| `POST` | `/api/copilot/chat` | 3 |
| `GET` | `/api/workspaces/{id}/export` | 4 |

Upload and generation paths include the owning workspace ID. This is the proposed Phase 1 API shape for review.

## Proposed Phase 1 request and response bodies

| Endpoint | Request | Success response |
| --- | --- | --- |
| Generate | JSON with a nonempty `document_ids` array scoped to the workspace | SSE `progress`, then exactly one `result` or `error` event. A result includes the persisted `workflow_id` and validated `workflow`. |

Use an ordinary HTTP error for validation failures detected before starting the stream. For errors detected after streaming begins, send the same error envelope in the terminal event. Progress events report named stages and their status.

## Additional error fields planned for generation

Generation can add diagnostic fields to the current application error envelope:

```json
{
  "error": {
    "code": "document_parse_failed",
    "message": "The DOCX file could not be parsed completely.",
    "details": {},
    "request_id": "..."
  }
}
```

Parse failures must be explicit. The service must not silently continue with incomplete content.
