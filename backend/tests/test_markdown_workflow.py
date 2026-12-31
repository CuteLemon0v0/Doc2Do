import json
from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient, MockTransport, Request, Response
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai import provider
from app.core.config import Settings, get_settings
from app.database import Base
from app.database.models import DocumentModel
from app.database.session import get_session
from app.main import create_app
from app.schemas.workflow import WorkflowDocumentRef
from app.workflow.generator import Extraction, InvalidWorkflowError, map_workflow


def events(body: str) -> list[tuple[str, dict]]:
    return [
        (name.removeprefix("event: "), json.loads(data.removeprefix("data: ")))
        for name, data in (frame.splitlines() for frame in body.strip().split("\n\n"))
    ]


async def test_markdown_consent_review_and_checklist(monkeypatch: pytest.MonkeyPatch) -> None:
    application = create_app()
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    config = Settings(
        LLM_BASE_URL="https://model.test/v1", LLM_API_KEY="synthetic-key", LLM_MODEL="test-model"
    )
    requests: list[Request] = []
    extraction: dict[str, object] = {}
    provider_behavior = "normal"

    def model_response(request: Request) -> Response:
        requests.append(request)
        if provider_behavior == "redirect":
            return Response(307, headers={"Location": "https://other.test"})
        payload = json.loads(request.content)
        content = (
            {"status": "ok"}
            if payload["messages"][1]["content"] == "Doc2Do connection test."
            else extraction
        )
        return Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": json.dumps(content)},
                        "finish_reason": "stop",
                    }
                ]
            },
        )

    async def session_override() -> AsyncIterator[AsyncSession]:
        async with sessions() as session:
            yield session

    application.dependency_overrides[get_session] = session_override
    application.dependency_overrides[get_settings] = lambda: config
    def model_client(**options: object) -> AsyncClient:
        return AsyncClient(**(options | {"transport": MockTransport(model_response)}))

    monkeypatch.setattr(provider.httpx, "AsyncClient", model_client)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        transport = ASGITransport(app=application)
        async with AsyncClient(transport=transport, base_url="http://test") as api:
            assert (await api.get("/api/model")).json()["model"] == "test-model"
            assert (await api.post("/api/model/test")).json() == {"status": "ok"}
            assert len(requests) == 1
            assert b"Doc2Do connection test." in requests.pop().content

            first = await api.post("/api/workspaces", json={"name": "Markdown review"})
            second = await api.post("/api/workspaces", json={"name": "Other"})
            workspace = f"/api/workspaces/{first.json()['id']}"
            workflows = f"{workspace}/workflows"
            other = f"/api/workspaces/{second.json()['id']}/workflows"
            uploaded = await api.post(
                f"{workspace}/documents",
                files={
                    "file": (
                        "private-name.md",
                        "# Private heading\n\nInspect the panel.\n\nPrivate note.\n",
                    )
                },
            )
            document = uploaded.json()
            selected = document["blocks"][1]["id"]
            excluded = document["blocks"][2]["id"]
            preview_input = {"document_id": document["document_id"], "block_ids": [selected]}
            extraction = {
                "name": "Panel inspection",
                "steps": [
                    {
                        "id": "check",
                        "type": "check",
                        "title": "Inspect panel",
                        "needs_confirmation": False,
                        "citations": [{"block_id": selected, "quote": "Inspect the panel."}],
                    },
                    {
                        "id": "log",
                        "type": "task",
                        "title": "Record the result",
                        "depends_on": ["check"],
                        "needs_confirmation": False,
                        "citations": [
                            {"block_id": excluded, "quote": "Private note."},
                            {"block_id": selected, "quote": "Unsupported claim."},
                        ],
                    },
                ],
            }

            assert (await api.post(f"{other}/preview", json=preview_input)).status_code == 404
            assert (
                await api.post(
                    f"{workflows}/preview",
                    json={
                        **preview_input,
                        "block_ids": ["unknown"],
                    },
                )
            ).status_code == 422
            preview_response = await api.post(f"{workflows}/preview", json=preview_input)
            assert preview_response.status_code == 201
            preview = preview_response.json()
            assert "Inspect the panel." in preview_response.text
            for secret in ("synthetic-key", "Private heading", "Private note", "private-name"):
                assert secret not in preview_response.text
            consent = {"preview_id": preview["preview_id"]}
            assert (await api.post(f"{other}/generate", json=consent)).status_code == 409
            assert (await api.post(f"{workflows}/generate", json=preview_input)).status_code == 422
            assert not requests

            generated = await api.post(f"{workflows}/generate", json=consent)
            frames = events(generated.text)
            assert [name for name, _ in frames] == ["progress"] * 3 + ["result"], frames
            assert [data["stage"] for _, data in frames[:-1]] == ["extract", "validate", "save"]
            assert str(requests[0].url) == preview["endpoint"]
            assert requests[0].headers["Authorization"] == "Bearer synthetic-key"
            assert json.loads(requests[0].content) == preview["body"]
            assert (await api.post(f"{workflows}/generate", json=consent)).status_code == 409
            assert len(requests) == 1

            result = frames[-1][1]
            workflow_path = f"{workflows}/{result['workflow_id']}"
            draft = (await api.get(workflow_path)).json()
            assert draft["confirmed_at"] is None and draft["tasks"] == []
            assert draft["workflow"] == result["workflow"]
            assert (await api.get(f"{other}/{draft['id']}")).status_code == 404
            _, check, log, _ = draft["workflow"]["nodes"]
            assert check["evidence"][0]["block_ids"] == [selected]
            assert not check["needs_confirmation"]
            assert log["needs_confirmation"] and log["evidence"] == []
            assert (
                await api.post(
                    f"{workflow_path}/confirm",
                    json={
                        "revision": draft["revision"],
                        "acknowledged_node_ids": [],
                    },
                )
            ).status_code == 422

            edit = {
                "revision": draft["revision"],
                "title": "Review and record results",
                "description": "",
                "instructions": ["Write down the panel state."],
                "expected_result": None,
            }
            edited_check = await api.patch(f"{workflow_path}/nodes/{check['id']}", json=edit)
            check_after_edit = edited_check.json()["workflow"]["nodes"][1]
            assert check_after_edit["needs_confirmation"]
            assert check_after_edit["evidence"][0]["block_ids"] == [selected]
            assert check_after_edit["evidence"][0]["status"] == "needs_confirmation"
            edit["revision"] = edited_check.json()["revision"]
            node_path = f"{workflow_path}/nodes/{log['id']}"
            edited = await api.patch(node_path, json=edit)
            assert edited.status_code == 200, edited.text
            assert edited.json()["workflow"]["nodes"][2]["title"] == edit["title"]
            assert (await api.patch(node_path, json=edit)).status_code == 409
            confirmation = {
                "revision": edited.json()["revision"],
                "acknowledged_node_ids": [check["id"], log["id"]],
            }
            missing_review = await api.post(
                f"{workflow_path}/confirm",
                json={**confirmation, "acknowledged_node_ids": [log["id"]]},
            )
            assert missing_review.json()["error"]["code"] == "review_required"
            confirmed = await api.post(f"{workflow_path}/confirm", json=confirmation)
            assert confirmed.status_code == 200, confirmed.text
            checklist = confirmed.json()["tasks"]
            assert {task["node_id"] for task in checklist} == {check["id"], log["id"]}
            assert (await api.post(f"{workflow_path}/confirm", json=confirmation)).json()[
                "tasks"
            ] == checklist
            assert (
                await api.patch(
                    node_path,
                    json={
                        **edit,
                        "revision": confirmed.json()["revision"],
                    },
                )
            ).status_code == 409
            task_path = f"{workflow_path}/tasks/{checklist[0]['id']}"
            checked = await api.patch(task_path, json={"completed": True})
            assert checked.json()["status"] == "completed"
            reopened = (await api.get(workflow_path)).json()
            assert any(task["status"] == "completed" for task in reopened["tasks"])
            assert reopened["source_status"] == {document["document_id"]: "current"}

            changed = (await api.post(f"{workflows}/preview", json=preview_input)).json()
            config.llm_model = "different model"
            assert (
                await api.post(
                    f"{workflows}/generate",
                    json={
                        "preview_id": changed["preview_id"],
                    },
                )
            ).json()["error"]["code"] == "preview_changed"
            assert len(requests) == 1

            provider_behavior = "redirect"
            retry = (await api.post(f"{workflows}/preview", json=preview_input)).json()
            failure = await api.post(
                f"{workflows}/generate", json={"preview_id": retry["preview_id"]}
            )
            assert events(failure.text)[-1][1]["error"]["code"] == "model_redirect"
            assert len(requests) == 2
            assert len((await api.get(workflows)).json()) == 1

            provider_behavior = "normal"
            retry = (await api.post(f"{workflows}/preview", json=preview_input)).json()
            regenerated = await api.post(
                f"{workflows}/generate", json={"preview_id": retry["preview_id"]}
            )
            replacement = events(regenerated.text)[-1][1]
            assert replacement["workflow_id"] != reopened["id"]
            assert replacement["workflow"]["version"] == 2
            previous_version = await api.get(workflow_path)
            assert any(task["status"] == "completed" for task in previous_version.json()["tasks"])

            extraction = {"name": "Background only", "steps": []}
            retry = (await api.post(f"{workflows}/preview", json=preview_input)).json()
            no_action = await api.post(
                f"{workflows}/generate", json={"preview_id": retry["preview_id"]}
            )
            assert events(no_action.text)[-1][1]["error"]["code"] == "no_actionable_content"
            assert len((await api.get(workflows)).json()) == 2

            async with sessions.begin() as session:
                await session.execute(
                    update(DocumentModel)
                    .where(DocumentModel.id == UUID(document["document_id"]))
                    .values(content="Simulated out-of-band source change.")
                )
            saved_path = f"{workflows}/{replacement['workflow_id']}"
            stale = (await api.get(saved_path)).json()
            assert stale["source_status"] == {document["document_id"]: "changed"}
            assert stale["workflow"]["nodes"][1]["evidence"][0]["status"] == "needs_confirmation"
            stale_confirmation = await api.post(
                f"{saved_path}/confirm",
                json={"revision": stale["revision"], "acknowledged_node_ids": [log["id"]]},
            )
            assert stale_confirmation.json()["error"]["code"] == "review_required"
            unchecked = await api.patch(task_path, json={"completed": False})
            assert unchecked.json()["status"] == "pending"
    finally:
        await engine.dispose()


@pytest.mark.parametrize(
    ("prerequisites", "message"),
    [
        (["b"], "circular"),
        (["a"], "circular"),
        (["missing"], "unknown prerequisite"),
        (["b", "b"], "duplicate dependencies"),
    ],
)
def test_reject_invalid_dependencies(prerequisites: list[str], message: str) -> None:
    extraction = Extraction.model_validate(
        {
            "name": "Invalid",
            "steps": [
                {
                    "id": "a",
                    "type": "task",
                    "title": "A",
                    "needs_confirmation": True,
                    "depends_on": prerequisites,
                },
                {
                    "id": "b",
                    "type": "check",
                    "title": "B",
                    "needs_confirmation": True,
                    "depends_on": ["a"],
                },
            ],
        }
    )
    ref = WorkflowDocumentRef(document_id="doc", filename="doc.md", content_sha256="0" * 64)
    with pytest.raises(InvalidWorkflowError, match=message):
        map_workflow(extraction, [], ref)
