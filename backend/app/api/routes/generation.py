import json
from collections.abc import AsyncIterator
from datetime import timedelta
from hashlib import sha256
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import SQLAlchemyError

from app.ai.provider import ProviderError
from app.api.errors import ApiError
from app.api.routes.documents import require_document, stored_document
from app.api.routes.model import ModelSettings, require_provider
from app.api.routes.workspaces import Session
from app.database.models import (
    DocumentModel,
    GenerationPreviewModel,
    WorkflowModel,
    WorkspaceModel,
    utc_now,
)
from app.schemas.document import ParsedBlock
from app.schemas.workflow import WorkflowDocumentRef
from app.schemas.workflow_api import GenerationPreview, GenerationRequest, PreviewRequest
from app.workflow.generator import (
    SYSTEM_PROMPT,
    Extraction,
    InvalidWorkflowError,
    NoActionableContentError,
    extraction_input,
    map_workflow,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/workflows")
MAX_SOURCE_BYTES = 64 * 1024


def selected_blocks(document: DocumentModel, block_ids: list[str]) -> list[ParsedBlock]:
    wanted = set(block_ids)
    blocks = [block for block in stored_document(document).blocks if block.id in wanted]
    if len(wanted) != len(block_ids) or len(blocks) != len(wanted):
        raise ApiError(422, "invalid_blocks", "Select unique source blocks from this document.")
    return blocks


def request_digest(endpoint: str, body: dict[str, object]) -> str:
    serialized = json.dumps([endpoint, body], sort_keys=True, ensure_ascii=False)
    return sha256(serialized.encode("utf-8")).hexdigest()


@router.post("/preview", response_model=GenerationPreview, status_code=201)
async def preview_generation(
    workspace_id: UUID, request: PreviewRequest, session: Session, settings: ModelSettings
) -> GenerationPreview:
    provider = require_provider(settings)
    document = await require_document(workspace_id, request.document_id, session)
    blocks = selected_blocks(document, request.block_ids)
    prompt = extraction_input(blocks)
    if len(prompt.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise ApiError(413, "source_limit", "Select fewer blocks. The model input limit is 64 KiB.")
    body = provider.payload(SYSTEM_PROMPT, prompt)
    now = utc_now()
    await session.execute(
        delete(GenerationPreviewModel).where(GenerationPreviewModel.expires_at <= now)
    )
    preview = GenerationPreviewModel(
        workspace_id=workspace_id,
        document_id=document.id,
        block_ids=[block.id for block in blocks],
        request_digest=request_digest(provider.endpoint, body),
        expires_at=now + timedelta(minutes=15),
    )
    session.add(preview)
    await session.commit()
    return GenerationPreview(
        preview_id=preview.id,
        expires_at=preview.expires_at,
        endpoint=provider.endpoint,
        model=provider.model,
        body=body,
    )


def event(name: str, **data: object) -> str:
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post(
    "/generate",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def generate_workflow(
    workspace_id: UUID, request: GenerationRequest, session: Session, settings: ModelSettings
) -> StreamingResponse:
    provider = require_provider(settings)
    consumed = (
        await session.execute(
            delete(GenerationPreviewModel)
            .where(
                GenerationPreviewModel.id == request.preview_id,
                GenerationPreviewModel.workspace_id == workspace_id,
                GenerationPreviewModel.expires_at > utc_now(),
            )
            .returning(
                GenerationPreviewModel.document_id,
                GenerationPreviewModel.block_ids,
                GenerationPreviewModel.request_digest,
            )
        )
    ).one_or_none()
    await session.commit()
    if consumed is None:
        raise ApiError(
            409, "preview_unavailable", "Open a new preview before sending to the model."
        )

    document = await require_document(workspace_id, consumed.document_id, session)
    blocks = selected_blocks(document, consumed.block_ids)
    prompt = extraction_input(blocks)
    body = provider.payload(SYSTEM_PROMPT, prompt)
    if request_digest(provider.endpoint, body) != consumed.request_digest:
        raise ApiError(409, "preview_changed", "The request changed. Review a new preview.")
    document_ref = WorkflowDocumentRef(
        document_id=str(document.id),
        filename=document.filename,
        content_sha256=sha256(document.content.encode("utf-8")).hexdigest(),
    )
    await session.rollback()

    async def stream() -> AsyncIterator[str]:
        try:
            yield event("progress", stage="extract")
            extraction = await provider.generate_structured(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=prompt,
                output_model=Extraction,
            )
            yield event("progress", stage="validate")
            workflow = map_workflow(extraction, blocks, document_ref)
            yield event("progress", stage="save")
            async with session:
                # Updating the workspace serializes version allocation with other writers.
                await session.execute(
                    update(WorkspaceModel)
                    .where(WorkspaceModel.id == workspace_id)
                    .values(updated_at=utc_now())
                )
                latest = await session.scalar(
                    select(func.max(WorkflowModel.version)).where(
                        WorkflowModel.workspace_id == workspace_id
                    )
                )
                workflow.version = (latest or 0) + 1
                saved = WorkflowModel(workspace_id=workspace_id, **workflow.model_dump(mode="json"))
                session.add(saved)
                await session.commit()
                workflow_id = str(saved.id)
            yield event(
                "result", workflow_id=workflow_id, workflow=workflow.model_dump(mode="json")
            )
        except ProviderError as exc:
            yield event("error", error={"code": exc.code, "message": str(exc)})
        except InvalidWorkflowError as exc:
            yield event("error", error={"code": "invalid_workflow", "message": str(exc)})
        except NoActionableContentError as exc:
            yield event("error", error={"code": "no_actionable_content", "message": str(exc)})
        except SQLAlchemyError:
            yield event(
                "error",
                error={
                    "code": "workflow_save_failed",
                    "message": "The draft could not be saved.",
                },
            )

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
