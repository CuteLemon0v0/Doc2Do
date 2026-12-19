from typing import Protocol

from app.schemas.document import ParsedDocument
from app.schemas.workflow import WorkflowDefinition


class WorkflowGenerator(Protocol):
    async def generate(self, documents: list[ParsedDocument]) -> WorkflowDefinition:
        """Generate a validated, evidence-linked workflow without inventing facts."""
        ...
