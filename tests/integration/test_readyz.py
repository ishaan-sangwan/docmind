import pytest
from httpx import AsyncClient


@pytest.mark.integration
async def test_readyz_returns_200_when_db_is_up(client: AsyncClient) -> None:
    response = await client.get("/readyz")
    assert response.status_code == 200
