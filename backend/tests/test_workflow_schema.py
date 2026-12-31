import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.workflow import WorkflowDefinition


def valid_workflow() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "name": "Docker deployment",
        "nodes": [
            {
                "id": "start",
                "type": "start",
                "title": "Start",
                "position": {"x": 0, "y": 0},
            },
            {
                "id": "build-image",
                "type": "task",
                "title": "Build image",
                "position": {"x": 0, "y": 120},
                "needs_confirmation": True,
                "evidence": [
                    {
                        "document_id": "docker-guide",
                        "block_ids": ["section-4.2-paragraph-1"],
                        "section": "4.2 Build image",
                        "status": "needs_confirmation",
                    }
                ],
            },
            {
                "id": "end",
                "type": "end",
                "title": "Done",
                "position": {"x": 0, "y": 240},
            },
        ],
        "edges": [
            {"id": "start-build", "source": "start", "target": "build-image"},
            {"id": "build-end", "source": "build-image", "target": "end"},
        ],
    }


def test_workflow_contract_accepts_evidence_linked_graph() -> None:
    workflow = WorkflowDefinition.model_validate(valid_workflow())

    assert workflow.schema_version == "1.0"
    assert workflow.nodes[1].needs_confirmation is True
    assert workflow.edges[0].source == "start"


def test_workflow_rejects_unknown_edge_target() -> None:
    payload = valid_workflow()
    payload["edges"] = [{"id": "broken", "source": "start", "target": "missing"}]

    with pytest.raises(ValidationError, match="unknown node"):
        WorkflowDefinition.model_validate(payload)


def test_workflow_requires_one_start_and_an_end() -> None:
    payload = valid_workflow()
    nodes = payload["nodes"]
    assert isinstance(nodes, list)
    nodes[0]["type"] = "task"

    with pytest.raises(ValidationError, match="exactly one start"):
        WorkflowDefinition.model_validate(payload)


def test_workflow_rejects_circular_edges() -> None:
    payload = valid_workflow()
    edges = payload["edges"]
    assert isinstance(edges, list)
    edges.append({"id": "end-start", "source": "end", "target": "start"})
    with pytest.raises(ValidationError, match="circular dependency"):
        WorkflowDefinition.model_validate(payload)


def test_committed_schema_matches_pydantic() -> None:
    schema_file = Path(__file__).resolve().parents[2] / "docs/schemas/workflow.schema.json"
    assert json.loads(schema_file.read_text(encoding="utf-8")) == (
        WorkflowDefinition.model_json_schema()
    )
