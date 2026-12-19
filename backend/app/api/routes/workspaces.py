from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.errors import ApiError
from app.database.models import WorkspaceModel
from app.database.session import get_session
from app.schemas.workspace import WorkspaceCreate, WorkspaceRead, WorkspaceRename

Session = Annotated[AsyncSession, Depends(get_session)]
router = APIRouter(prefix="/workspaces")


async def require_workspace(session: AsyncSession, workspace_id: UUID) -> WorkspaceModel:
    workspace = await session.get(WorkspaceModel, workspace_id)
    if workspace is None:
        raise ApiError(404, "workspace_not_found", "This workspace does not exist.")
    return workspace


@router.post("", response_model=WorkspaceRead, status_code=201)
async def create_workspace(payload: WorkspaceCreate, session: Session) -> WorkspaceModel:
    workspace = WorkspaceModel(name=payload.name, description=payload.description)
    session.add(workspace)
    await session.commit()
    return workspace


@router.get("", response_model=list[WorkspaceRead])
async def list_workspaces(session: Session) -> list[WorkspaceModel]:
    query = select(WorkspaceModel).order_by(WorkspaceModel.updated_at.desc(), WorkspaceModel.id)
    return list(await session.scalars(query))


@router.get("/{workspace_id}", response_model=WorkspaceRead)
async def read_workspace(workspace_id: UUID, session: Session) -> WorkspaceModel:
    return await require_workspace(session, workspace_id)


@router.patch("/{workspace_id}", response_model=WorkspaceRead)
async def rename_workspace(
    workspace_id: UUID, payload: WorkspaceRename, session: Session
) -> WorkspaceModel:
    workspace = await require_workspace(session, workspace_id)
    workspace.name = payload.name
    await session.commit()
    return workspace
