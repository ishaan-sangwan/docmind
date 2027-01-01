import asyncio
from uuid import uuid4

import jwt
import pytest
from httpx import AsyncClient

from docmind.config.settings import settings
from packages.auth.jwt_service import JWTService

pytestmark = pytest.mark.integration

PASSWORD = "correct horse"


@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "JWT_SECRET", "x" * 32)


def new_user(**overrides: str) -> dict[str, str]:
    user = {"name": "Ada", "email": f"{uuid4()}@example.com", "password": PASSWORD}
    return user | overrides


async def signup(client: AsyncClient, user: dict[str, str]) -> str:
    response = await client.post("/api/v1/auth/signup", json=user)
    assert response.status_code == 201, response.text
    token = response.json()["access_token"]
    return str(JWTService(settings).authenticate(f"Bearer {token}").id)


async def login(client: AsyncClient, email: str, password: str = PASSWORD):
    return await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )


async def test_login_returns_a_token_for_the_user_who_signed_up(
    client: AsyncClient,
) -> None:
    user = new_user()
    user_id = await signup(client, user)

    response = await login(client, user["email"].upper())

    assert response.status_code == 200
    body = response.json()
    claims = jwt.decode(body["access_token"], "x" * 32, algorithms=["HS256"])
    assert claims["id"] == user_id
    assert "exp" in claims
    assert body["expires_in"] == settings.JWT_EXPIRE_MINUTES * 60


async def test_wrong_password_and_unknown_email_look_the_same(
    client: AsyncClient,
) -> None:
    user = new_user()
    await signup(client, user)

    wrong = await login(client, user["email"], "wrong password")
    unknown = await login(client, "nobody@example.com")

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


async def test_deactivated_user_cannot_log_in(client: AsyncClient) -> None:
    user = new_user()
    user_id = await signup(client, user)
    await client.delete(f"/api/v1/users/{user_id}")

    assert (await login(client, user["email"])).status_code == 401


async def test_email_can_only_be_registered_once(client: AsyncClient) -> None:
    user = new_user()
    await signup(client, user)
    again = user | {"email": user["email"].upper()}

    response = await client.post("/api/v1/auth/signup", json=again)

    assert response.status_code == 409


async def test_concurrent_signups_create_one_account(client: AsyncClient) -> None:
    user = new_user()
    responses = await asyncio.gather(
        *(client.post("/api/v1/auth/signup", json=user) for _ in range(4))
    )
    assert sorted(r.status_code for r in responses) == [201, 409, 409, 409]


async def test_create_user_does_not_return_the_password(client: AsyncClient) -> None:
    user = new_user()
    response = await client.post("/api/v1/users/", json=user)

    assert response.status_code == 200
    assert response.json()["password"] is None
    # Logging in only works if the password was stored as a hash.
    assert (await login(client, user["email"])).status_code == 200


@pytest.mark.parametrize(
    "bad", [{"email": "nope"}, {"password": "short"}, {"password": "é" * 40}]
)
async def test_signup_rejects_invalid_input(
    client: AsyncClient, bad: dict[str, str]
) -> None:
    response = await client.post("/api/v1/auth/signup", json=new_user(**bad))
    assert response.status_code == 422
