from httpx import AsyncClient


async def test_healthz_return_200(dead_db_client: AsyncClient) -> None:
    response = await dead_db_client.get("/healthz")
    assert response.status_code == 200


async def test_readyz_returns_503_when_db_is_down(dead_db_client: AsyncClient) -> None:
    response = await dead_db_client.get("readyz")
    assert response.status_code == 503
