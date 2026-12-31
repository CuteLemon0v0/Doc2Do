from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.common import UtcDatetime
from app.schemas.task import TaskStatus
from app.schemas.workflow import WorkflowDefinition
from app.workflow.generator import Instruction, Title

BlockId = Annotated[str, StringConstraints(min_length=1, max_length=120)]
SourceStatus = Literal["current", "changed", "unavailable"]


class PreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: UUID
    block_ids: list[BlockId] = Field(min_length=1, max_length=500)


class GenerationPreview(BaseModel):
    preview_id: UUID
    expires_at: UtcDatetime
    endpoint: str
    model: str
    body: dict[str, object]


class GenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preview_id: UUID


class WorkflowSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    version: int
    confirmed_at: UtcDatetime | None


class ChecklistTask(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    node_id: str
    status: TaskStatus


class WorkflowRead(WorkflowSummary):
    revision: int
    workflow: WorkflowDefinition
    tasks: list[ChecklistTask]
    source_status: dict[str, SourceStatus]


class NodeEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revision: int = Field(ge=1)
    title: Title
    description: str = Field(max_length=5000)
    instructions: list[Instruction] = Field(max_length=100)
    expected_result: str | None = Field(max_length=2000)


class WorkflowConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revision: int = Field(ge=1)
    acknowledged_node_ids: set[str] = Field(max_length=500)


class TaskCompletion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    completed: bool = Field(strict=True)
