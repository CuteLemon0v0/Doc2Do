from hashlib import sha256
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import select, update

from app.api.errors import ApiError
from app.api.routes.documents import stored_document
from app.api.routes.workspaces import Session, require_workspace
from app.database.models import DocumentModel, TaskModel, WorkflowModel, utc_now
from app.schemas.task import TaskStatus
from app.schemas.workflow import EvidenceStatus, NodeType, WorkflowDefinition
from app.schemas.workflow_api import (
    ChecklistTask,
    NodeEdit,
    SourceStatus,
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


async def review_definition(
    workflow: WorkflowModel, session: Session
) -> tuple[WorkflowDefinition, dict[str, SourceStatus]]:
    definition = definition_for(workflow)
    refs = {ref.document_id: ref for ref in definition.document_refs}
    ids: list[UUID] = []
    for doc_id in refs:
        try:
            ids.append(UUID(doc_id))
        except ValueError:
            continue
    documents = (
        await session.scalars(
            select(DocumentModel).where(
                DocumentModel.workspace_id == workflow.workspace_id, DocumentModel.id.in_(ids)
            )
        )
        if ids else []
    )
    statuses: dict[str, SourceStatus] = dict.fromkeys(refs, "unavailable")
    blocks: dict[str, dict[str, str]] = {}
    for document in documents:
        doc_id = str(document.id)
        if doc_id not in refs:
            continue
        fingerprint = sha256(document.content.encode("utf-8")).hexdigest()
        if fingerprint != refs[doc_id].content_sha256:
            statuses[doc_id] = "changed"
        else:
            statuses[doc_id] = "current"
            blocks[doc_id] = {block.id: block.text for block in stored_document(document).blocks}
    for node in definition.nodes:
        for evidence in node.evidence:
            source = blocks.get(evidence.document_id, {})
            if not all(block_id in source for block_id in evidence.block_ids) or (
                evidence.quote and not any(
                    evidence.quote in source[block_id] for block_id in evidence.block_ids
                )
            ):
                evidence.status = EvidenceStatus.NEEDS_CONFIRMATION
                node.needs_confirmation = True
    return definition, statuses


async def workflow_response(workflow: WorkflowModel, session: Session) -> WorkflowRead:
    definition, statuses = await review_definition(workflow, session)
    tasks = await session.scalars(select(TaskModel).where(TaskModel.workflow_id == workflow.id))
    return WorkflowRead(
        **WorkflowSummary.model_validate(workflow).model_dump(),
        revision=workflow.revision,
        workflow=definition,
        tasks=[ChecklistTask.model_validate(task) for task in tasks],
        source_status=statuses,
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
    edits = request.model_dump(exclude={"revision"})
    if any(getattr(node, field) != value for field, value in edits.items()):
        for field, value in edits.items():
            setattr(node, field, value)
        node.needs_confirmation = True
        node.metadata["edited_by_user"] = True
        for evidence in node.evidence:
            evidence.status = EvidenceStatus.NEEDS_CONFIRMATION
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
    definition, _ = await review_definition(workflow, session)
    nodes = definition.nodes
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
