# Phase 1 implementation plan

The Markdown workflow, from upload through a manually confirmed checklist, is implemented. See the [API contracts](api-contract.md) for the current endpoints and the [README](../README.md) for the model settings and review steps. The plan below records the broader implementation work, including PDF and DOCX.

The [Phase 1A acceptance report](phase-1a-acceptance.md) records the local validation results and the remaining real-model and deployment checks.

## Outcome

A developer can create a workspace, upload one supported technical document, observe parsing/generation progress, and receive a validated, evidence-linked Workflow JSON document. The UI may render the result minimally; full editing belongs to Phase 2.

## Delivery order

1. **M1 Markdown slice.** Workspace management, Markdown upload and parsing, persisted source blocks, and a source review screen.
2. **M2 Markdown generation.** OpenAI-compatible structured extraction, deterministic workflow mapping, and source evidence validation.
3. **M3 product integration.** Display real progress and saved Markdown workflows on the canvas, then apply the same flow to PDF and DOCX. Validate deployment with Docker Compose and PostgreSQL.

## Work packages

### 1. Workspace persistence

- Implement workspace repository and service.
- Add create/list/get API routes using the existing schemas.
- Add transaction and not-found error handling.
- Add PostgreSQL integration tests.

### 2. Safe upload pipeline

- Add multipart upload under a workspace.
- For Markdown, validate the extension, UTF-8 content, and configured size limit. Store decoded source and parsed blocks in the document row.
- Add format-appropriate validation when PDF and DOCX enter the slice.
- Return explicit parse/upload failures.

### 3. Document parsers

- Implement PDF parser with PyMuPDF, retaining page numbers.
- Implement DOCX parser with headings, paragraphs, lists, and tables.
- Implement Markdown parser with heading hierarchy, lists, code blocks, and tables.
- Produce stable block IDs and `ParsedDocument`.
- Add fixtures for normal, malformed, empty, and oversized documents.

### 4. OpenAI-compatible provider

- Implement configuration validation without logging secrets.
- Implement timeout, retry classification, and typed errors.
- Request structured output matching an intermediate extraction model.
- Keep provider response objects inside the `ai` module.

### 5. Evidence-first workflow generation

- Define extraction prompt and intermediate step/condition schema.
- Map extracted items to `WorkflowDefinition` deterministically.
- Require block IDs for supported claims.
- Mark unsupported details as `needs_confirmation`.
- Reject invalid graphs with actionable diagnostics.

### 6. Generation progress

- Implement an in-process generation job state for v0.1.
- Publish parse, extract, map, and validate stages through SSE.
- Do not add Redis or a distributed queue in this phase.

### 7. Contract integration

- Export the JSON Schema in CI.
- Generate or verify frontend types from the contract.
- Render the resulting graph in the existing React Flow foundation.

## Tests required before Phase 1 completion

- Unit tests for each parser and graph mapping rule.
- Contract tests for supported and rejected Workflow JSON payloads.
- API tests for workspace creation, upload validation, and generation errors.
- Integration test covering Markdown upload through persisted workflow retrieval.
- One manual Docker deployment document demonstration.

## Phase 1 definition of done

- No hardcoded generated workflow is returned by production API routes.
- Every supported node includes source evidence or is marked for confirmation.
- Malformed and partially readable documents return explicit errors.
- API keys and source contents are absent from logs and exports.
- Tests, lint, schema generation, and frontend build pass.
