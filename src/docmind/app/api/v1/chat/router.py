import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated, Any
from uuid import UUID

import anyio
from fastapi import APIRouter, Depends, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)
from langfuse.langchain import CallbackHandler

from agent.agent import DocMindAgent, get_agent
from docmind.app.deps import ChatDeps
from docmind.db.services.chat import ChatNotFound
from docmind.utils.models.chats import Chat, ChatMessage, Producers
from packages.auth import UserDeps
from packages.auth.jwt_service import get_user
from packages.logging import get_logger

from .models import ChatRequest

logger = get_logger(__file__)

chat_router = APIRouter(prefix="/chat", tags=["chat"], dependencies=[Depends(get_user)])

AgentDeps = Annotated[DocMindAgent, Depends(get_agent)]


@dataclass(slots=True, frozen=True)
class OpenChat:
    chat: Chat
    history: list[BaseMessage]


async def open_chat(
    request: ChatRequest, chat_service: ChatDeps, user: UserDeps
) -> OpenChat:
    """Find or start the chat. A dependency, so it can fail before the 200 is sent."""
    if request.chat_id is None:
        chat = await chat_service.create_chat(title=request.query, user_id=user.id)
        return OpenChat(chat, [])
    try:
        chat = await chat_service.get_chat(user.id, request.chat_id)
        messages = await chat_service.get_chat_messages(user.id, request.chat_id)
    except ChatNotFound as e:
        raise HTTPException(status_code=404, detail="chat not found") from e
    return OpenChat(
        chat,
        [
            HumanMessage(content=m.content)
            if m.producer == Producers.HUMAN
            else AIMessage(content=m.content)
            for m in messages
            if m.content
        ],
    )


def cited(answer: str, sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the sources whose numbers the answer uses, like [1] or [2, 3]."""
    groups = re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", answer)
    numbers = {int(n) for group in groups for n in group.split(",")}
    return [source for source in sources if source["n"] in numbers]


@chat_router.get("/")
async def list_chats(chat_service: ChatDeps, user: UserDeps) -> list[Chat]:
    """List the user's chats, most recently used first."""
    return await chat_service.get_chat_list(user.id)


@chat_router.get("/{chat_id}/messages")
async def list_messages(
    chat_id: UUID, chat_service: ChatDeps, user: UserDeps
) -> list[ChatMessage]:
    """List a chat's messages, oldest first."""
    try:
        return await chat_service.get_chat_messages(user.id, chat_id)
    except ChatNotFound as e:
        raise HTTPException(status_code=404, detail="chat not found") from e


@chat_router.post("/stream", response_class=EventSourceResponse)
async def stream_chat(
    request: ChatRequest,
    agent: AgentDeps,
    chat_service: ChatDeps,
    opened: Annotated[OpenChat, Depends(open_chat)],
) -> AsyncIterator[ServerSentEvent]:
    """Stream the agent's answer as Server-Sent Events, saving both sides of the chat.

    Events: `chat` {id, title}, `tool_call` {name}, `tool_result` {name},
    `sources` {sources} (what citation numbers in the answer refer to),
    `token` {text}, then exactly one of `done` {trace_id} or `error` {message}.
    """
    chat = opened.chat
    tracer = CallbackHandler()
    response = ""
    sources: list[dict[str, Any]] = []
    yield ServerSentEvent(event="chat", data={"id": str(chat.id), "title": chat.title})
    try:
        question = HumanMessage(content=request.query)
        await chat_service.add_message(
            ChatMessage(
                content=request.query, chat_id=chat.id, producer=Producers.HUMAN
            )
        )
        try:
            async for chunk, _metadata in agent.astream(
                {"messages": [*opened.history, question]},
                config={"callbacks": [tracer]},
                stream_mode="messages",
            ):
                if isinstance(chunk, ToolMessage):
                    yield ServerSentEvent(
                        event="tool_result", data={"name": chunk.name}
                    )
                    if chunk.artifact:
                        sources.extend(chunk.artifact)
                        yield ServerSentEvent(
                            event="sources", data={"sources": chunk.artifact}
                        )
                elif isinstance(chunk, AIMessageChunk):
                    for call in chunk.tool_call_chunks:
                        # Only a call's first chunk has a name; the rest carry arguments.
                        if call["name"]:
                            yield ServerSentEvent(
                                event="tool_call", data={"name": call["name"]}
                            )
                    if text := str(chunk.text):
                        response += text
                        yield ServerSentEvent(event="token", data={"text": text})
        finally:
            # Also keeps what was written before a failure, or before the reader
            # pressed Stop: that cancels this task, hence the shield.
            if response:
                with anyio.CancelScope(shield=True):
                    await chat_service.add_message(
                        ChatMessage(
                            content=response,
                            chat_id=chat.id,
                            producer=Producers.AI,
                            sources=cited(response, sources),
                        )
                    )
    except Exception:
        # The 200 status is already sent, so failures have to be reported in-band.
        logger.exception("agent stream failed")
        yield ServerSentEvent(
            event="error", data={"message": "The agent failed to answer."}
        )
    else:
        if response:
            yield ServerSentEvent(event="done", data={"trace_id": tracer.last_trace_id})
        else:
            # For example, the model spent its whole token limit on thinking.
            logger.error("agent finished without an answer")
            yield ServerSentEvent(
                event="error", data={"message": "The agent finished without an answer."}
            )
