from pathlib import PurePosixPath
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.errors import ApiError
from app.api.routes.workspaces import Session, require_workspace
from app.core.config import get_settings
from app.database.models import DocumentModel, utc_now
from app.document.parsers.base import ParseError
from app.document.parsers.markdown import MarkdownParser
from app.schemas.document import DocumentSummary, StoredDocument

router = APIRouter(prefix="/workspaces/{workspace_id}/documents")
markdown_parser = MarkdownParser()


def stored_document(document: DocumentModel) -> StoredDocument:
    return StoredDocument.model_validate(
        {
            **document.metadata_json,
            "document_id": document.id,
            "filename": document.filename,
            "file_type": document.file_type,
            "created_at": document.created_at,
        }
    )


@router.post("", response_model=StoredDocument, status_code=201)
async def upload_document(
    workspace_id: UUID, file: Annotated[UploadFile, File()], session: Session
) -> StoredDocument:
    workspace = await require_workspace(session, workspace_id)
    filename = PurePosixPath((file.filename or "").replace("\\", "/")).name
    if PurePosixPath(filename).suffix.lower() not in {".md", ".markdown"}:
        raise ApiError(415, "unsupported_document_type", "Choose a .md or .markdown file.")
    if len(filename) > 255 or any(ord(character) < 32 for character in filename):
        raise ApiError(422, "invalid_filename", "The document filename is invalid.")
    max_mb = get_settings().max_upload_mb
    limit = max_mb * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise ApiError(413, "document_too_large", f"The document exceeds the {max_mb} MB limit.")
    try:
        parsed = await run_in_threadpool(markdown_parser.parse, filename, content)
    except ParseError as exc:
        raise ApiError(422, "document_parse_failed", str(exc)) from exc

    metadata = parsed.model_dump(mode="json", include={"title", "blocks", "warnings"})
    document = DocumentModel(
        workspace_id=workspace_id,
        filename=filename,
        file_type=parsed.file_type.value,
        content=content.decode("utf-8-sig"),
        metadata_json=metadata,
    )
    workspace.updated_at = utc_now()
    session.add(document)
    await session.commit()
    return stored_document(document)


@router.get("", response_model=list[DocumentSummary])
async def list_documents(workspace_id: UUID, session: Session) -> list[DocumentSummary]:
    await require_workspace(session, workspace_id)
    query = (
        select(
            DocumentModel.id.label("document_id"),
            DocumentModel.filename,
            DocumentModel.file_type,
            DocumentModel.created_at,
        )
        .where(DocumentModel.workspace_id == workspace_id)
        .order_by(DocumentModel.created_at.desc(), DocumentModel.id)
    )
    rows = (await session.execute(query)).mappings()
    return [DocumentSummary.model_validate(row) for row in rows]


async def require_document(
    workspace_id: UUID, document_id: UUID, session: AsyncSession
) -> DocumentModel:
    query = select(DocumentModel).where(
        DocumentModel.id == document_id, DocumentModel.workspace_id == workspace_id
    )
    document = await session.scalar(query)
    if document is None:
        raise ApiError(404, "document_not_found", "This document is not in the workspace.")
    return document


@router.get("/{document_id}", response_model=StoredDocument)
async def read_document(workspace_id: UUID, document_id: UUID, session: Session) -> StoredDocument:
    return stored_document(await require_document(workspace_id, document_id, session))
