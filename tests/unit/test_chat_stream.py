import json
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from langchain_core.messages import AIMessageChunk, ToolMessage

from agent.agent import get_agent
from docmind.app.api.v1 import v1_router
from docmind.app.deps import get_chat_service
from docmind.utils.models.chats import Chat, ChatMessage
from packages.auth.jwt_service import get_user
from packages.auth.models import AuthUser

URL = "/v1/chat/stream"
CHAT_ID = uuid4()


class FakeAgent:
    def __init__(self, chunks: list[Any], error: Exception | None = None) -> None:
        self.chunks = chunks
        self.error = error

    async def astream(self, *_: Any, **__: Any) -> AsyncIterator[Any]:
        for chunk in self.chunks:
            yield chunk, {}
        if self.error:
            raise self.error


class FakeChatService:
    def __init__(self) -> None:
        self.messages: list[ChatMessage] = []

    async def create_chat(self, title: str, user_id: UUID) -> Chat:
        return Chat(id=CHAT_ID, title=title, user_id=user_id)

    async def add_message(self, message: ChatMessage) -> None:
        self.messages.append(message)

    def saved(self) -> list[tuple[str, str]]:
        return [(str(m.producer), m.content) for m in self.messages]


def make_client(
    agent: FakeAgent, chats: FakeChatService | None = None, *, logged_in: bool = True
) -> AsyncClient:
    chats = chats or FakeChatService()
    app = FastAPI()
    app.include_router(v1_router)
    app.dependency_overrides[get_agent] = lambda: agent
    app.dependency_overrides[get_chat_service] = lambda: chats
    if logged_in:
        app.dependency_overrides[get_user] = lambda: AuthUser(id=uuid4())
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


def parse(body: str) -> list[tuple[str, Any]]:
    events = []
    for block in body.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((fields["event"], json.loads(fields["data"])))
    return events


async def test_streams_tool_activity_and_text_but_not_thinking() -> None:
    call = {"name": "search", "args": "", "id": "1", "index": 0}
    args = {"name": None, "args": "{}", "id": None, "index": 0}
    agent = FakeAgent(
        [
            AIMessageChunk(content=[{"type": "thinking", "thinking": "secret"}]),
            AIMessageChunk(content="", tool_call_chunks=[call]),
            AIMessageChunk(content="", tool_call_chunks=[args]),
            ToolMessage(content="private chunk", tool_call_id="1", name="search"),
            AIMessageChunk(content=[{"type": "text", "text": "Hello\n"}]),
            AIMessageChunk(content="world"),
        ]
    )
    chats = FakeChatService()
    async with make_client(agent, chats) as client:
        response = await client.post(URL, json={"query": "hi"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert parse(response.text) == [
        ("chat", {"id": str(CHAT_ID), "title": "hi"}),
        ("tool_call", {"name": "search"}),
        ("tool_result", {"name": "search"}),
        ("token", {"text": "Hello\n"}),
        ("token", {"text": "world"}),
        ("done", {"trace_id": None}),
    ]
    assert chats.saved() == [("human", "hi"), ("ai", "Hello\nworld")]


async def test_failure_ends_with_an_error_event_that_hides_details() -> None:
    agent = FakeAgent([AIMessageChunk(content="Hel")], RuntimeError("db password"))
    chats = FakeChatService()
    async with make_client(agent, chats) as client:
        response = await client.post(URL, json={"query": "hi"})

    assert [name for name, _ in parse(response.text)] == ["chat", "token", "error"]
    assert "db password" not in response.text
    assert chats.saved() == [("human", "hi"), ("ai", "Hel")]


async def test_an_answer_with_no_text_is_an_error_and_is_not_saved() -> None:
    thinking = AIMessageChunk(content=[{"type": "thinking", "thinking": "hmm"}])
    chats = FakeChatService()
    async with make_client(FakeAgent([thinking]), chats) as client:
        response = await client.post(URL, json={"query": "hi"})

    assert [name for name, _ in parse(response.text)] == ["chat", "error"]
    assert chats.saved() == [("human", "hi")]


@pytest.mark.parametrize("query", ["", "   ", "x" * 4001])
async def test_rejects_invalid_queries(query: str) -> None:
    async with make_client(FakeAgent([])) as client:
        response = await client.post(URL, json={"query": query})
    assert response.status_code == 422


@pytest.mark.parametrize("authorization", ["nope", "Bearer garbage"])
async def test_requires_a_valid_bearer_token(authorization: str) -> None:
    async with make_client(FakeAgent([]), logged_in=False) as client:
        response = await client.post(
            URL, json={"query": "hi"}, headers={"Authorization": authorization}
        )
    assert response.status_code == 401


async def test_sends_sources_and_saves_only_the_cited_ones() -> None:
    sources = [{"n": n, "file_name": "a.pdf", "page": n} for n in (1, 2, 3, 12)]
    result = ToolMessage(content="x", tool_call_id="1", name="s", artifact=sources)
    chats = FakeChatService()
    answer = AIMessageChunk(content="Yes [1]. Also [3, 12], not 2 or [99].")
    async with make_client(FakeAgent([result, answer]), chats) as client:
        response = await client.post(URL, json={"query": "hi"})

    assert ("sources", {"sources": sources}) in parse(response.text)
    saved = chats.messages[-1].sources
    assert saved is not None
    assert [source["n"] for source in saved] == [1, 3, 12]
