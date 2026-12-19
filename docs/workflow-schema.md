# Workflow JSON contract

The Workflow JSON contract is the shared boundary between document understanding, AI generation, persistence, import/export, React Flow, and task synchronization.

The authoritative schema is generated from `backend/app/schemas/workflow.py` into `docs/schemas/workflow.schema.json`.

## Compatibility

- `schema_version` identifies the contract format and is currently `1.0`.
- `version` identifies a saved revision of one workflow.
- Readers must reject unknown schema versions rather than guessing.
- Pydantic models forbid unknown fields at graph-critical levels.

The JSON Schema describes shape and field constraints. Cross-reference and graph rules run through Pydantic when the API accepts a payload. Phase 1 will also check evidence IDs against the persisted blocks from the workspace.

## Graph rules

1. Node and edge IDs are unique.
2. Exactly one `start` node is required.
3. At least one `end` node is required.
4. Every edge references known nodes.
5. Self-referencing edges are rejected.
6. Nodes can be `start`, `task`, `condition`, `check`, or `end`.
7. Task state can be `pending`, `running`, `completed`, `failed`, `blocked`, or `paused`.

## Evidence and uncertainty

Each important node should contain one or more evidence references. An evidence reference identifies:

- source `document_id`;
- stable parser `block_ids`;
- optional section and page;
- an optional short supporting quote;
- whether the claim is `supported` or `needs_confirmation`.

When the source does not provide a concrete command or parameter, the generator sets `needs_confirmation: true`. It must not fill the gap with a plausible-looking value.

## Minimal example

```json
{
  "schema_version": "1.0",
  "name": "Docker deployment",
  "description": "Example only",
  "version": 1,
  "nodes": [
    {
      "id": "start",
      "type": "start",
      "title": "Start",
      "description": "",
      "position": { "x": 0, "y": 0 },
      "status": "pending",
      "instructions": [],
      "evidence": [],
      "needs_confirmation": false,
      "metadata": {}
    },
    {
      "id": "done",
      "type": "end",
      "title": "Done",
      "description": "",
      "position": { "x": 0, "y": 120 },
      "status": "pending",
      "instructions": [],
      "evidence": [],
      "needs_confirmation": false,
      "metadata": {}
    }
  ],
  "edges": [
    { "id": "start-done", "source": "start", "target": "done" }
  ],
  "document_refs": []
}
```

## Task synchronization

Task rows are derived from actionable workflow nodes. The workflow remains the structural source of truth, while task rows hold mutable execution state. A workflow edit service in Phase 2 must preserve task state for unchanged node IDs, create tasks for new actionable nodes, and archive or explicitly resolve removed-node tasks.
