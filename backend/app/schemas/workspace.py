from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.common import UtcDatetime


class WorkspaceRename(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class WorkspaceCreate(WorkspaceRename):
    description: str | None = Field(default=None, max_length=2000)


class WorkspaceRead(WorkspaceCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: UtcDatetime
    updated_at: UtcDatetime
