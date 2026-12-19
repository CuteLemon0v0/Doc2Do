# Doc2Do architecture

## Scope

Doc2Do v0.1 starts as a modular monolith. The browser application and API are separate deployable processes, while domain behavior remains in one backend codebase. This keeps local deployment simple and preserves clear seams for future extraction only if real load or ownership boundaries require it.

## System context

```text
Browser
  │
  ├── React/Vite application
  │     ├── Home and upload experience
  │     ├── React Flow workspace
  │     └── Contextual Copilot panel
  │
  └── FastAPI /api
        ├── document   parsing and stable source blocks
        ├── ai         OpenAI-compatible provider boundary
        ├── workflow   generation, validation, and versioning
        ├── task       human-controlled task state
        ├── copilot    workspace-context conversations
        ├── export     privacy-safe JSON import/export
        └── database   SQLAlchemy models and PostgreSQL
```

## Backend module boundaries

| Module | Responsibility | Must not own |
| --- | --- | --- |
| `api` | HTTP transport, validation, response mapping | document parsing or prompting |
| `document` | file validation, parsing, stable source locations | workflow inference |
| `ai` | provider configuration, structured generation, provider errors | product-domain decisions |
| `workflow` | graph generation, graph rules, versioning | executing arbitrary commands |
| `task` | task state transitions, notes, progress, history | workflow generation |
| `copilot` | context assembly and proposed changes | direct workflow mutation without confirmation |
| `export` | import/export validation and redaction | exporting private documents by default |
| `database` | persistence models and session lifecycle | business orchestration |

## Persistence

PostgreSQL is the supported database. Phase 0 creates four core tables:

- `workspaces` owns documents and workflow versions.
- `documents` stores normalized content and parser metadata.
- `workflows` stores versioned node, edge, and document-reference payloads.
- `tasks` stores the execution state associated with one workflow node.

JSON columns are intentionally used for the versioned graph contract. Relational columns retain ownership, ordering, lookup, and lifecycle fields. This prevents a premature graph-table design while keeping workspace and task queries indexable.

## Source evidence rule

Parsers produce stable block IDs and locations. Generated nodes reference those block IDs through `EvidenceReference`. If the source does not support a generated detail, the node or evidence must use `needs_confirmation`; concrete commands, parameters, and business rules must not be invented.

## LLM provider boundary

`LLMProvider.generate_structured` is the only Phase 1 generation primitive. The provider receives a system prompt, user prompt, and Pydantic output model. It must either return a validated object or raise a typed provider error. Provider-specific response shapes do not cross this boundary.

## Security and privacy defaults

- API keys are environment-only and are never persisted in workflow exports.
- Uploaded files are planned for local storage. In Phase 1, generation sends selected text to the user-configured LLM endpoint, which may be remote.
- Export packages omit source content, environment variables, task history, and chat history by default.
- Doc2Do never executes generated commands in v0.1.
- Copilot workflow edits produce a proposal and require explicit confirmation.

## Deployment

Docker Compose runs PostgreSQL, the FastAPI API, and the Vite development frontend. This is the Phase 0 developer topology, not a production scaling recommendation.

## Architectural decisions deferred

- Vector search and pgvector are deferred until document scale demonstrates a need.
- Background queues are deferred until synchronous/SSE generation becomes insufficient.
- Authentication, multi-tenancy, billing, and enterprise authorization are out of v0.1 scope.
- Multi-agent orchestration and command execution are explicitly out of scope.
