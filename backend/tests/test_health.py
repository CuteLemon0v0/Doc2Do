from httpx import ASGITransport, AsyncClient

from app.main import create_app


async def test_health_endpoint() -> None:
    transport = ASGITransport(app=create_app())
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "doc2do-api",
        "version": "0.1.0",
    }


async def test_openapi_exposes_phase_zero_routes() -> None:
    transport = ASGITransport(app=create_app())
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        schema = (await client.get("/openapi.json")).json()
        meta = await client.get("/api/meta")

    assert "/api/health" in schema["paths"]
    assert "/api/meta" in schema["paths"]
    assert meta.status_code == 200
    assert [phase["available"] for phase in meta.json()["capabilities"]] == [True, False]
