from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import select, update

from app.api.errors import ApiError
from app.api.routes.workspaces import Session, require_workspace
from app.database.models import TaskModel, WorkflowModel, utc_now
from app.schemas.task import TaskStatus
from app.schemas.workflow import NodeType, WorkflowDefinition
from app.schemas.workflow_api import (
    ChecklistTask,
    NodeEdit,
    TaskCompletion,
    WorkflowConfirmation,
    WorkflowRead,
    WorkflowSummary,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/workflows")


async def require_workflow(
    workspace_id: UUID, workflow_id: UUID, session: Session
) -> WorkflowModel:
    workflow = await session.scalar(
        select(WorkflowModel).where(
            WorkflowModel.id == workflow_id, WorkflowModel.workspace_id == workspace_id
        )
    )
    if workflow is None:
        raise ApiError(404, "workflow_not_found", "This workflow is not in the workspace.")
    return workflow


def definition_for(workflow: WorkflowModel) -> WorkflowDefinition:
    return WorkflowDefinition.model_validate(workflow, from_attributes=True)


async def workflow_response(workflow: WorkflowModel, session: Session) -> WorkflowRead:
    tasks = await session.scalars(select(TaskModel).where(TaskModel.workflow_id == workflow.id))
    return WorkflowRead(
        **WorkflowSummary.model_validate(workflow).model_dump(),
        revision=workflow.revision,
        workflow=definition_for(workflow),
        tasks=[ChecklistTask.model_validate(task) for task in tasks],
    )


async def change_draft(
    workflow: WorkflowModel, revision: int, session: Session, **fields: object
) -> None:
    updated = await session.scalar(
        update(WorkflowModel)
        .where(
            WorkflowModel.id == workflow.id,
            WorkflowModel.confirmed_at.is_(None),
            WorkflowModel.revision == revision,
        )
        .values(**fields, revision=revision + 1, updated_at=utc_now())
        .returning(WorkflowModel.id)
    )
    if updated is None:
        raise ApiError(409, "draft_changed", "The draft changed. Reopen it before continuing.")


@router.get("", response_model=list[WorkflowSummary])
async def list_workflows(workspace_id: UUID, session: Session) -> list[WorkflowSummary]:
    await require_workspace(session, workspace_id)
    workflows = await session.scalars(
        select(WorkflowModel)
        .where(WorkflowModel.workspace_id == workspace_id)
        .order_by(WorkflowModel.version.desc())
    )
    return [WorkflowSummary.model_validate(workflow) for workflow in workflows]


@router.get("/{workflow_id}", response_model=WorkflowRead)
async def read_workflow(workspace_id: UUID, workflow_id: UUID, session: Session) -> WorkflowRead:
    workflow = await require_workflow(workspace_id, workflow_id, session)
    return await workflow_response(workflow, session)


@router.patch("/{workflow_id}/nodes/{node_id}", response_model=WorkflowRead)
async def edit_node(
    workspace_id: UUID, workflow_id: UUID, node_id: str, request: NodeEdit, session: Session
) -> WorkflowRead:
    workflow = await require_workflow(workspace_id, workflow_id, session)
    definition = definition_for(workflow)
    node = next((node for node in definition.nodes if node.id == node_id), None)
    if node is None or node.type in {NodeType.START, NodeType.END}:
        raise ApiError(404, "step_not_found", "Choose an editable workflow step.")
    node.title = request.title
    node.description = request.description
    node.instructions = request.instructions
    node.expected_result = request.expected_result
    await change_draft(
        workflow, request.revision, session, nodes=definition.model_dump(mode="json")["nodes"]
    )
    await session.commit()
    await session.refresh(workflow)
    return await workflow_response(workflow, session)


@router.post("/{workflow_id}/confirm", response_model=WorkflowRead)
async def confirm_workflow(
    workspace_id: UUID, workflow_id: UUID, request: WorkflowConfirmation, session: Session
) -> WorkflowRead:
    workflow = await require_workflow(workspace_id, workflow_id, session)
    if workflow.confirmed_at is not None:
        return await workflow_response(workflow, session)
    nodes = definition_for(workflow).nodes
    required = {node.id for node in nodes if node.needs_confirmation}
    if request.acknowledged_node_ids != required:
        raise ApiError(422, "review_required", "Acknowledge each step marked for confirmation.")
    await change_draft(workflow, request.revision, session, confirmed_at=utc_now())
    session.add_all(
        [
            TaskModel(workflow_id=workflow.id, node_id=node.id)
            for node in nodes
            if node.type in {NodeType.TASK, NodeType.CHECK}
        ]
    )
    await session.commit()
    await session.refresh(workflow)
    return await workflow_response(workflow, session)


@router.patch("/{workflow_id}/tasks/{task_id}", response_model=ChecklistTask)
async def set_task_completion(
    workspace_id: UUID, workflow_id: UUID, task_id: UUID, request: TaskCompletion, session: Session
) -> ChecklistTask:
    workflow = await require_workflow(workspace_id, workflow_id, session)
    if workflow.confirmed_at is None:
        raise ApiError(404, "task_not_found", "This task is not in the confirmed workflow.")
    status = TaskStatus.COMPLETED if request.completed else TaskStatus.PENDING
    task = await session.scalar(
        update(TaskModel)
        .where(TaskModel.id == task_id, TaskModel.workflow_id == workflow.id)
        .values(status=status, updated_at=utc_now())
        .returning(TaskModel)
    )
    if task is None:
        raise ApiError(404, "task_not_found", "This task is not in the confirmed workflow.")
    await session.commit()
    return ChecklistTask.model_validate(task)
