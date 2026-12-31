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

## Model, drafts, and the checklist

| Method | Path | Request and result |
| --- | --- | --- |
| `GET` | `/api/model` | Read model readiness, model name, and destination |
| `POST` | `/api/model/test` | Send a fixed synthetic prompt and validate the response |
| `POST` | `/api/workspaces/{id}/workflows/preview` | Send `document_id` and selected `block_ids` to the local API. Receive `201` with the one-use `preview_id`, destination, request body, and expiration. |
| `POST` | `/api/workspaces/{id}/workflows/generate` | Authorize the preview with `{"preview_id":"…"}`. Receive a server-sent event stream. |
| `GET` | `/api/workspaces/{id}/workflows` | List saved workflows, newest first |
| `GET` | `/api/workspaces/{id}/workflows/{workflow_id}` | Read a workflow, its edit revision, confirmation time, and checklist |
| `PATCH` | `/api/workspaces/{id}/workflows/{workflow_id}/nodes/{node_id}` | Update draft step text using `revision`, `title`, `description`, `instructions`, and `expected_result` |
| `POST` | `/api/workspaces/{id}/workflows/{workflow_id}/confirm` | Confirm the draft with `revision` and `acknowledged_node_ids`. Return the confirmed workflow and its new checklist. |
| `PATCH` | `/api/workspaces/{id}/workflows/{workflow_id}/tasks/{task_id}` | Set a checkbox with `{"completed":true}` or `{"completed":false}`. Return the updated task. |

The preview is local and expires in 15 minutes. Generation consumes it before any provider request. A changed payload or destination requires a fresh preview. Generation emits `progress` events with `extract`, `validate`, and `save` stages, followed by a `result` with the persisted `workflow_id` and validated `workflow`, or an `error` with the application error envelope. Validation failures before the stream use ordinary HTTP errors.

The provider accepts one Markdown document's selected blocks per draft. Evidence is validated against those exact blocks. Unverifiable citations are removed and affected steps require explicit human acknowledgement before confirmation. A stale revision returns `409` when editing or confirming a draft. Repeating confirmation of a confirmed workflow returns its existing checklist.

A valid empty model extraction ends with `no_actionable_content` and creates no draft. The model client may retry connection establishment once within its timeout. After a sent request fails, a new preview authorizes the next attempt.

Workflow reads include `source_status` by document ID with `current`, `changed`, or `unavailable`. It describes integrity against the original document fingerprint. Editing step content retains original excerpts and requires a new acknowledgement. Changed sources, missing blocks and unmatched quotes require human review.

Decision edges carry their outcome in `condition`. A node with `metadata.dependency_mode` set to `any` joins alternative paths. The checklist displays branch outcomes and prerequisites and records each checked item. The person executing the workflow chooses which path applies. A fresh generation creates another version with independent task state.
