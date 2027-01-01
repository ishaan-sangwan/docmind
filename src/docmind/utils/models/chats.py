from dataclasses import dataclass
from enum import StrEnum
from typing import Any
from uuid import UUID


class Producers(StrEnum):
    AI = "ai"
    HUMAN = "human"


@dataclass(slots=True, frozen=True)
class ChatMessage:
    content: str
    chat_id: UUID
    producer: Producers
    # The passages an answer cites: n, chunk_id, file_id, file_name and page.
    sources: list[dict[str, Any]] | None = None


@dataclass(slots=True, frozen=True)
class Chat:
    id: UUID
    title: str
    user_id: UUID
