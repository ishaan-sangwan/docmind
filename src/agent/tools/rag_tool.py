from typing import Any, TypedDict

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import AIMessage, AnyMessage, ToolMessage

from docmind.config.settings import settings
from docmind.db.services.chunks import ChunksService
from docmind.db.session import make_engine, make_sessionmaker
from docmind.utils.models.chunks import ChunkMatch
from rag_injestions.embedder.factory import get_embedder
from rag_injestions.embedder.schema import QueryEmbedding

MAX_RESULTS = 5


class Source(TypedDict):
    """What a citation number stands for."""

    n: int
    chunk_id: str
    file_id: str
    file_name: str
    page: int | None


def first_number(messages: list[AnyMessage], tool_call_id: str | None) -> int:
    """Return where this search starts counting, so that no number is used twice."""
    used = [
        source["n"]
        for message in messages
        if isinstance(message, ToolMessage)
        for source in message.artifact or []
    ]
    # Searches requested together run at the same time and can't see each other's
    # results, so each gets its own block of numbers.
    last = messages[-1] if messages else None
    calls = last.tool_calls if isinstance(last, AIMessage) else []
    position = next((i for i, c in enumerate(calls) if c["id"] == tool_call_id), 0)
    return max(used, default=0) + position * MAX_RESULTS + 1


def cite(matches: list[ChunkMatch], start: int) -> tuple[str, list[Source]]:
    """Number the matches, as text for the model and as sources for the app."""
    passages: list[str] = []
    sources: list[Source] = []
    for n, match in enumerate(matches, start):
        page = f", p. {match.page}" if match.page else ""
        passages.append(f"[{n}] {match.file_name}{page}\n{match.content}")
        sources.append(
            Source(
                n=n,
                chunk_id=str(match.chunk_id),
                file_id=str(match.file_id),
                file_name=match.file_name,
                page=match.page,
            )
        )
    return "\n\n".join(passages) or "No matching passages were found.", sources


@tool(response_format="content_and_artifact")
async def get_relevant_documents(
    query: str, runtime: ToolRuntime[Any, Any]
) -> tuple[str, list[Source]]:
    """
    get relevant document chunks from knowledge base, based on query

    Input:
        query: the short specific query on which knowledge is needed
    """
    engine = make_engine(settings.POSTGRES_URL)
    sessionmaker = make_sessionmaker(engine)
    try:
        async with sessionmaker() as session:
            chunks_service = ChunksService(session)
            embedder = get_embedder(settings.EMBEDDER_TYPE)()
            embedding = await embedder.embedd_query(query)
            matches = await chunks_service.query(
                query_embedding=QueryEmbedding(vector=embedding), limit=MAX_RESULTS
            )
    finally:
        # Without this, every tool call in the API leaks a connection pool.
        await engine.dispose()
    return cite(matches, first_number(runtime.state["messages"], runtime.tool_call_id))
