from collections.abc import AsyncIterator
from pathlib import Path

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base
from app.database.session import get_session
from app.main import create_app

EXAMPLE = (
    Path(__file__).resolve().parents[2] / "examples/docker-deployment/docker-deployment.md"
)


async def test_markdown_upload_is_persisted_and_citable() -> None:
    application = create_app()
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def session_override() -> AsyncIterator[AsyncSession]:
        async with sessions() as session:
            yield session

    application.dependency_overrides[get_session] = session_override
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        transport = ASGITransport(app=application)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            workspaces = "/api/workspaces"
            created = await client.post(workspaces, json={"name": "Docker deployment"})
            assert created.status_code == 201
            workspace = created.json()
            first = f"{workspaces}/{workspace['id']}"
            renamed = await client.patch(first, json={"name": "Docker example"})
            assert renamed.json()["name"] == "Docker example"
            assert (await client.get(workspaces)).json()[0]["id"] == workspace["id"]
            assert (await client.get(first)).json()["name"] == "Docker example"

            documents = f"{first}/documents"
            source = EXAMPLE.read_bytes()
            upload = await client.post(documents, files={"file": (EXAMPLE.name, source)})
            assert upload.status_code == 201
            parsed = upload.json()
            assert parsed["title"] == "Deploy a Docker container locally"
            assert {"heading", "list_item", "table"}.issubset(
                {block["kind"] for block in parsed["blocks"]}
            )
            command = next(
                block for block in parsed["blocks"] if "docker run -d" in block["text"]
            )
            lines = source.decode("utf-8").splitlines()
            start, end = command["location"]["start_line"], command["location"]["end_line"]
            assert command["text"] == "\n".join(lines[start - 1 : end])
            assert command["location"]["section"].endswith("Pull the image and start the container")

            document_id = parsed["document_id"]
            assert (await client.get(documents)).json()[0]["document_id"] == document_id
            assert (await client.get(f"{documents}/{document_id}")).json() == parsed
            second = await client.post(workspaces, json={"name": "Other workspace"})
            other_docs = f"{workspaces}/{second.json()['id']}/documents"
            assert (await client.get(f"{other_docs}/{document_id}")).status_code == 404

            invalid = await client.post(documents, files={"file": ("broken.md", b"\xff")})
            assert invalid.status_code == 422
            assert invalid.json()["error"]["code"] == "document_parse_failed"
            unsupported = await client.post(documents, files={"file": ("guide.pdf", b"PDF")})
            assert unsupported.status_code == 415
            assert len((await client.get(documents)).json()) == 1
    finally:
        await engine.dispose()
