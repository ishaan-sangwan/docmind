from typing import Any
from uuid import uuid4

import pytest
from langchain.agents import create_agent
from langchain_core.language_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agent.tools import rag_tool
from docmind.utils.models.chunks import ChunkMatch


def match(content: str, page: int | None) -> ChunkMatch:
    return ChunkMatch(
        content=content,
        distance=0.1,
        file_id=uuid4(),
        file_name="a.pdf",
        chunk_id=uuid4(),
        page=page,
    )


class FakeModel(GenericFakeChatModel):
    def bind_tools(self, *_: Any, **__: Any) -> "FakeModel":
        return self


def search(*ids: str) -> AIMessage:
    name = rag_tool.get_relevant_documents.name
    calls = [{"name": name, "args": {"query": i}, "id": i} for i in ids]
    return AIMessage(content="", tool_calls=calls)


def test_passages_name_their_file_and_page() -> None:
    matches = [match("Apples.", 59), match("Pears.", None)]

    text, sources = rag_tool.cite(matches, 6)

    assert text == "[6] a.pdf, p. 59\nApples.\n\n[7] a.pdf\nPears."
    assert [(s["n"], s["page"]) for s in sources] == [(6, 59), (7, None)]
    assert sources[0]["chunk_id"] == str(matches[0].chunk_id)


async def test_numbers_are_never_reused_across_searches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Embedder:
        async def embedd_query(self, _: str) -> list[float]:
            return [0.0]

    async def query(*_: Any, limit: int, **__: Any) -> list[ChunkMatch]:
        return [match("text", 1)] * limit

    monkeypatch.setattr(rag_tool, "get_embedder", lambda _: Embedder)
    monkeypatch.setattr(rag_tool.ChunksService, "query", query)
    replies = iter([search("a", "b"), search("c"), AIMessage(content="Done [1].")])
    agent = create_agent(FakeModel(messages=replies), [rag_tool.get_relevant_documents])

    result = await agent.ainvoke({"messages": [HumanMessage(content="hi")]})

    tools = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    numbers = {m.tool_call_id: [s["n"] for s in m.artifact] for m in tools}
    assert numbers == {
        "a": [1, 2, 3, 4, 5],
        "b": [6, 7, 8, 9, 10],
        "c": [11, 12, 13, 14, 15],
    }
    assert "[11] a.pdf, p. 1" in tools[-1].content
