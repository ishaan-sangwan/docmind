import json
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

import pytest
from httpx import AsyncClient
from langchain_core.messages import AIMessageChunk, ToolMessage

from agent.agent import get_agent
from docmind.config.settings import settings

pytestmark = pytest.mark.integration

SOURCE = {"n": 1, "file_id": "f", "chunk_id": "c", "file_name": "a.pdf", "page": 9}


class RecordingAgent:
    """Answers with the number of messages it was given."""

    def __init__(self) -> None:
        self.seen: list[list[str]] = []

    async def astream(self, input: dict[str, Any], **_: Any) -> AsyncIterator[Any]:
        self.seen.append([m.content for m in input["messages"]])
        yield ToolMessage(content="", tool_call_id="1", artifact=[SOURCE]), {}
        yield AIMessageChunk(content=f"answer {len(self.seen)} [1]"), {}


@pytest.fixture
def agent(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> RecordingAgent:
    monkeypatch.setattr(settings, "JWT_SECRET", "x" * 32)
    agent = RecordingAgent()
    client._transport.app.dependency_overrides[get_agent] = lambda: agent
    return agent


async def sign_up(client: AsyncClient) -> dict[str, str]:
    user = {"name": "A", "email": f"{uuid4()}@example.com", "password": "long enough"}
    response = await client.post("/api/v1/auth/signup", json=user)
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def ask(client: AsyncClient, headers: dict[str, str], **body: str) -> str:
    response = await client.post("/api/v1/chat/stream", json=body, headers=headers)
    assert response.status_code == 200, response.text
    assert "event: done" in response.text
    data = response.text.split("event: chat\ndata: ")[1].split("\n")[0]
    return json.loads(data)["id"]


async def test_continuing_a_chat_saves_it_and_gives_the_agent_its_history(
    client: AsyncClient, agent: RecordingAgent
) -> None:
    headers = await sign_up(client)
    chat_id = await ask(client, headers, query="first")
    assert await ask(client, headers, query="second", chat_id=chat_id) == chat_id

    assert agent.seen == [["first"], ["first", "answer 1 [1]", "second"]]
    response = await client.get(f"/api/v1/chat/{chat_id}/messages", headers=headers)
    assert [(m["producer"], m["content"]) for m in response.json()] == [
        ("human", "first"),
        ("ai", "answer 1 [1]"),
        ("human", "second"),
        ("ai", "answer 2 [1]"),
    ]
    assert [m["sources"] for m in response.json()] == [None, [SOURCE], None, [SOURCE]]


async def test_chats_are_listed_by_latest_use(
    client: AsyncClient, agent: RecordingAgent
) -> None:
    headers = await sign_up(client)
    older = await ask(client, headers, query="older")
    await ask(client, headers, query="newer")
    await ask(client, headers, query="again", chat_id=older)

    response = await client.get("/api/v1/chat/", headers=headers)
    assert [chat["title"] for chat in response.json()] == ["older", "newer"]


async def test_chats_are_private(client: AsyncClient, agent: RecordingAgent) -> None:
    chat_id = await ask(client, await sign_up(client), query="secret")
    stranger = await sign_up(client)

    assert (await client.get("/api/v1/chat/", headers=stranger)).json() == []
    messages = await client.get(f"/api/v1/chat/{chat_id}/messages", headers=stranger)
    reply = await client.post(
        "/api/v1/chat/stream",
        json={"query": "hi", "chat_id": chat_id},
        headers=stranger,
    )
    assert messages.status_code == reply.status_code == 404
    assert len(agent.seen) == 1
