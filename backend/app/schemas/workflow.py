from enum import StrEnum
from graphlib import CycleError, TopologicalSorter
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.task import TaskStatus


class NodeType(StrEnum):
    START = "start"
    TASK = "task"
    CONDITION = "condition"
    CHECK = "check"
    END = "end"


class EvidenceStatus(StrEnum):
    SUPPORTED = "supported"
    NEEDS_CONFIRMATION = "needs_confirmation"


class Position(BaseModel):
    x: float
    y: float


class EvidenceReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1, max_length=120)
    block_ids: list[str] = Field(min_length=1)
    section: str | None = Field(default=None, max_length=500)
    page: int | None = Field(default=None, ge=1)
    quote: str | None = Field(default=None, max_length=1000)
    status: EvidenceStatus = EvidenceStatus.SUPPORTED


class WorkflowNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,99}$")]
    type: NodeType
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=5000)
    position: Position
    status: TaskStatus = TaskStatus.PENDING
    instructions: list[str] = Field(default_factory=list, max_length=100)
    expected_result: str | None = Field(default=None, max_length=2000)
    evidence: list[EvidenceReference] = Field(default_factory=list)
    needs_confirmation: bool = False
    metadata: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class WorkflowEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,99}$")]
    source: str
    target: str
    label: str | None = Field(default=None, max_length=160)
    condition: str | None = Field(default=None, max_length=1000)


class WorkflowDocumentRef(BaseModel):
    document_id: str
    filename: str
    content_sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class WorkflowDefinition(BaseModel):
    """Versioned contract shared by AI generation, API storage, export, and UI."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    name: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=2000)
    version: int = Field(default=1, ge=1)
    nodes: list[WorkflowNode] = Field(min_length=2, max_length=500)
    edges: list[WorkflowEdge] = Field(default_factory=list, max_length=2000)
    document_refs: list[WorkflowDocumentRef] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_graph(self) -> "WorkflowDefinition":
        node_ids = [node.id for node in self.nodes]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("workflow node ids must be unique")

        edge_ids = [edge.id for edge in self.edges]
        if len(edge_ids) != len(set(edge_ids)):
            raise ValueError("workflow edge ids must be unique")

        prerequisites: dict[str, set[str]] = {node_id: set() for node_id in node_ids}
        for edge in self.edges:
            if edge.source not in prerequisites or edge.target not in prerequisites:
                raise ValueError(f"edge {edge.id} references an unknown node")
            if edge.source == edge.target:
                raise ValueError(f"edge {edge.id} cannot connect a node to itself")
            prerequisites[edge.target].add(edge.source)
        try:
            TopologicalSorter(prerequisites).prepare()
        except CycleError as exc:
            raise ValueError("workflow contains a circular dependency") from exc

        start_nodes = [node for node in self.nodes if node.type == NodeType.START]
        end_nodes = [node for node in self.nodes if node.type == NodeType.END]
        if len(start_nodes) != 1:
            raise ValueError("workflow must contain exactly one start node")
        if not end_nodes:
            raise ValueError("workflow must contain at least one end node")

        return self
