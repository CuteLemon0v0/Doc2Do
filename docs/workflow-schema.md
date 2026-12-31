# Workflow JSON contract

The Workflow JSON contract is the shared boundary between document understanding, AI generation, persistence, import/export, React Flow, and task synchronization.

The authoritative schema is generated from `backend/app/schemas/workflow.py` into `docs/schemas/workflow.schema.json`.

## Compatibility

- `schema_version` identifies the contract format and is currently `1.0`.
- `version` identifies a saved workflow within its workspace. The workflow API's separate `revision` field tracks changes to its draft.
- Readers must reject unknown schema versions rather than guessing.
- Pydantic models forbid unknown fields at graph-critical levels.

The JSON Schema describes shape and field constraints. The Markdown generator validates extraction dependencies and exact evidence quotes against the blocks in the approved preview before saving.

## Graph rules

1. Node and edge IDs are unique.
2. Exactly one `start` node is required.
3. At least one `end` node is required.
4. Every edge references known nodes.
5. Self-referencing edges are rejected.
6. Nodes can be `start`, `task`, `condition`, `check`, or `end`.
7. Task state can be `pending`, `running`, `completed`, `failed`, `blocked`, or `paused`.
8. Workflows are acyclic. A generated condition names its outcomes on outgoing edges. For a node with `metadata.dependency_mode: "any"`, any one of its prerequisite paths is sufficient. Other nodes require all listed prerequisites.

## Evidence and uncertainty

Each important node should contain one or more evidence references. An evidence reference identifies:

- source `document_id`;
- stable parser `block_ids`;
- optional section and page;
- an optional short supporting quote;
- whether the claim is `supported` or `needs_confirmation`.

The generated `supported` status records an exact quote in a selected source block. Whether a quote supports the meaning of a step requires human review. Missing details and invalid citations set `needs_confirmation: true`. Editing a step keeps the original citations and marks them for review against the edited text.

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

Confirmation creates one checklist row per task or check node. A confirmed workflow keeps its saved structure and text. Each task row records the user's checkbox as `pending` or `completed`. People use the displayed prerequisites and conditions to select a path manually.
