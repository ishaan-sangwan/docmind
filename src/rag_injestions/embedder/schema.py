from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class EmbedderType(StrEnum):
    MINIMAX = "minimax"
    GEMINI = "gemini"
    HUGGINGFACE = "huggingface"


@dataclass
class Embedding:
    vector: list[float]
    file_id: UUID
    content: str
    page: int | None = None


@dataclass
class QueryEmbedding:
    vector: list[float]
