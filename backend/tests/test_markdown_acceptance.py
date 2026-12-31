import json
from pathlib import Path

import httpx
import pytest

from app.ai import provider
from app.api.routes.model import TestResponse as ConnectionResponse
from app.core.config import Settings
from app.document.parsers.markdown import MarkdownParser
from app.schemas.workflow import WorkflowDocumentRef
from app.workflow.generator import (
    Extraction,
    InvalidWorkflowError,
    NoActionableContentError,
    map_workflow,
)

FIXTURES = Path(__file__).parent / "fixtures" / "markdown_eval"
DOCUMENT_REF = WorkflowDocumentRef(
    document_id="doc", filename="guide.md", content_sha256="0" * 64
)


def test_markdown_keeps_nested_context_and_exact_physical_lines() -> None:
    lines = [
        "# 项目 / Project",
        "",
        "## 安装",
        "文字与 Unicode 行分隔符\u2028保留 & <符号>。",
        "",
        "1. 安装 package",
        "   - [ ] Verify checksum",
        "     - Nested note",
        "2. Start",
        "",
        "### Diagnostics",
        "- [x] Check output",
        "- 只读备注",
        "",
        "```text",
        "示例 --help",
        "```",
        "",
        "| 名称 | Value |",
        "| --- | --- |",
        "| a\\|b | & |",
        "",
    ]
    parser = MarkdownParser()
    document = parser.parse("mixed.md", ("\ufeff" + "\r\n".join(lines)).encode())
    assert document.title == "项目 / Project"
    assert document.blocks == parser.parse("mixed.md", "\n".join(lines).encode()).blocks
    expected_locations = [
        ("heading", 1, 1),
        ("heading", 3, 3),
        ("paragraph", 4, 4),
        ("list_item", 6, 8),
        ("list_item", 9, 9),
        ("heading", 11, 11),
        ("list_item", 12, 12),
        ("list_item", 13, 13),
        ("code", 15, 17),
        ("table", 19, 21),
    ]
    assert len(document.blocks) == len(expected_locations)
    for block, (kind, first, last) in zip(document.blocks, expected_locations, strict=True):
        assert block.id == f"md-l{first}-l{last}-{kind}"
        assert (block.location.start_line, block.location.end_line) == (first, last)
        assert block.text == "\n".join(lines[first - 1:last])
    assert document.blocks[-1].location.section == "项目 / Project / 安装 / Diagnostics"


def test_evaluation_expectations_reference_the_synthetic_source() -> None:
    expected = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
    assert set(expected) == {path.name for path in FIXTURES.glob("*.md")} - {"README.md"}
    for name, case in expected.items():
        document = MarkdownParser().parse(name, (FIXTURES / name).read_bytes())
        for step in case["steps"].values():
            first, last = step["lines"]
            assert any(
                block.location.start_line <= first <= last <= block.location.end_line
                for block in document.blocks
            ), (name, step)
        for before, after in case["before"]:
            assert before in case["steps"] and after in case["steps"]


def test_branch_labels_and_alternative_join_survive_mapping() -> None:
    extraction = Extraction.model_validate(
        {
            "name": "Docker deployment",
            "steps": [
                {
                    "id": "docker", "type": "condition", "title": "Docker is installed?",
                    "needs_confirmation": False,
                    "branches": [
                        {"target": "use", "when": "Installed"},
                        {"target": "install", "when": "Missing"},
                    ],
                },
                {
                    "id": "use", "type": "task", "title": "Start the existing project container",
                    "needs_confirmation": False, "depends_on": ["docker"],
                },
                {
                    "id": "install", "type": "task", "title": "Install Docker",
                    "needs_confirmation": True, "depends_on": ["docker"],
                },
                {
                    "id": "configure", "type": "task", "title": "Configure and start",
                    "needs_confirmation": True, "depends_on": ["install"],
                },
                {
                    "id": "verify", "type": "check", "title": "Verify service",
                    "needs_confirmation": False, "depends_on": ["use", "configure"],
                    "dependency_mode": "any",
                },
            ],
        }
    )
    workflow = map_workflow(extraction, [], DOCUMENT_REF)
    branch_edges = {
        (edge.source, edge.target, edge.condition) for edge in workflow.edges if edge.condition
    }
    assert branch_edges == {
        ("step-docker", "step-use", "Installed"),
        ("step-docker", "step-install", "Missing"),
    }
    assert next(node for node in workflow.nodes if node.id == "step-verify").metadata == {
        "dependency_mode": "any"
    }
    extraction.steps[-1].dependency_mode = "all"
    with pytest.raises(InvalidWorkflowError, match="Mutually exclusive"):
        map_workflow(extraction, [], DOCUMENT_REF)
    extraction.steps[0].branches.pop()
    with pytest.raises(InvalidWorkflowError, match="Every condition exit"):
        map_workflow(extraction, [], DOCUMENT_REF)


def test_no_actionable_content_has_its_own_error() -> None:
    with pytest.raises(NoActionableContentError, match="no actionable"):
        map_workflow(Extraction(name="Overview", steps=[]), [], DOCUMENT_REF)


@pytest.mark.parametrize(
    ("response", "error"),
    [
        (httpx.Response(200, content=b""), "model_invalid_output"),
        (httpx.Response(200, json={"choices": []}), "model_invalid_output"),
        (httpx.Response(200, json={"choices": [{"message": {"content": "broken"}}]}),
         "model_invalid_output"),
        (httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]}),
         "model_invalid_output"),
        (httpx.Response(401, text="synthetic-private-response"), "model_auth_failed"),
        (httpx.Response(429, text="synthetic-private-response"), "model_temporarily_unavailable"),
        (httpx.Response(503, text="synthetic-private-response"), "model_temporarily_unavailable"),
        (None, "model_timeout"),
    ],
)
async def test_provider_errors_stay_actionable_and_do_not_repeat_a_sent_request(
    response: httpx.Response | None, error: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = 0
    client_type = httpx.AsyncClient

    def mock_response(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if response is None:
            raise httpx.ReadTimeout("synthetic-private-response", request=request)
        return response

    def mock_client(**options: object) -> httpx.AsyncClient:
        return client_type(**(options | {"transport": httpx.MockTransport(mock_response)}))

    monkeypatch.setattr(httpx, "AsyncClient", mock_client)
    model = provider.OpenAICompatibleProvider(
        Settings(LLM_BASE_URL="https://model.test/v1", LLM_MODEL="example",
                 LLM_API_KEY="synthetic-private-key")
    )
    with pytest.raises(provider.ProviderError) as exception:
        await model.generate_structured(
            system_prompt="Test", user_prompt="Synthetic content", output_model=ConnectionResponse
        )
    assert exception.value.code == error
    assert "synthetic-private" not in str(exception.value)
    assert calls == 1
