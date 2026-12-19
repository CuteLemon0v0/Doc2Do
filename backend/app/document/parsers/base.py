from typing import Protocol

from app.schemas.document import ParsedDocument, SupportedDocumentType


class ParseError(RuntimeError):
    """Raised when a source document cannot be parsed completely and safely."""


class DocumentParser(Protocol):
    supported_types: frozenset[SupportedDocumentType]

    def parse(self, filename: str, content: bytes) -> ParsedDocument:
        """Parse a document while preserving stable source locations."""
        ...
