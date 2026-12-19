from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import UtcDatetime


class SupportedDocumentType(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    MARKDOWN = "markdown"
    TEXT = "text"


class SourceLocation(BaseModel):
    section: str | None = None
    page: int | None = Field(default=None, ge=1)
    paragraph: int | None = Field(default=None, ge=1)
    start_line: int | None = Field(default=None, ge=1)
    end_line: int | None = Field(default=None, ge=1)


class ParsedBlock(BaseModel):
    id: str = Field(min_length=1, max_length=120)
    kind: str = Field(min_length=1, max_length=40)
    text: str
    location: SourceLocation


class ParsedDocument(BaseModel):
    document_id: UUID | None = None
    filename: str
    file_type: SupportedDocumentType
    title: str | None = None
    blocks: list[ParsedBlock]
    warnings: list[str] = Field(default_factory=list)


class DocumentSummary(BaseModel):
    document_id: UUID
    filename: str
    file_type: SupportedDocumentType
    created_at: UtcDatetime


class StoredDocument(ParsedDocument):
    document_id: UUID
    created_at: UtcDatetime
