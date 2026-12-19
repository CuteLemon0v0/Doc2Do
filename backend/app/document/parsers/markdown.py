from markdown_it import MarkdownIt
from markdown_it.token import Token

from app.document.parsers.base import ParseError
from app.schemas.document import ParsedBlock, ParsedDocument, SourceLocation, SupportedDocumentType

BLOCK_TYPES = {
    "heading_open": "heading",
    "paragraph_open": "paragraph",
    "table_open": "table",
    "blockquote_open": "blockquote",
    "fence": "code",
    "code_block": "code",
    "html_block": "html",
}


class MarkdownParser:
    supported_types = frozenset({SupportedDocumentType.MARKDOWN})

    def parse(self, filename: str, content: bytes) -> ParsedDocument:
        try:
            source = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ParseError("Markdown files must use UTF-8 encoding.") from exc
        if "\0" in source:
            raise ParseError("The Markdown file contains binary data.")

        # Match markdown-it's newline normalization without treating other Unicode
        # separators as line breaks.
        lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        tokens = MarkdownIt("commonmark").enable("table").parse(source)
        headings: list[tuple[int, str]] = []
        blocks: list[ParsedBlock] = []
        title = None

        for index, token in enumerate(tokens):
            kind = block_kind(token)
            if not kind or token.map is None:
                continue
            if kind == "heading":
                level = int(token.tag[1:])
                heading = tokens[index + 1].content
                while headings and headings[-1][0] >= level:
                    headings.pop()
                headings.append((level, heading))
                title = title or heading
            start, end = token.map
            block_text = "\n".join(lines[start:end]).rstrip("\n")
            end = start + block_text.count("\n") + 1
            blocks.append(
                ParsedBlock(
                    id=f"md-l{start + 1}-l{end}-{kind}",
                    kind=kind,
                    text=block_text,
                    location=SourceLocation(
                        section=" / ".join(label for _, label in headings) or None,
                        start_line=start + 1,
                        end_line=end,
                    ),
                )
            )

        if not blocks:
            raise ParseError("No readable content blocks were found in this Markdown file.")
        return ParsedDocument(
            filename=filename, file_type=SupportedDocumentType.MARKDOWN, title=title, blocks=blocks
        )


def block_kind(token: Token) -> str | None:
    if token.level == 0:
        return BLOCK_TYPES.get(token.type)
    if token.level == 1 and token.type == "list_item_open":
        return "list_item"
    return None
