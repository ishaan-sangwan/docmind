from dataclasses import dataclass
from typing import NotRequired, TypedDict
from uuid import UUID


class ChunkMetadata(TypedDict):
    file_id: UUID
    file_name: str
    # Set by the chunking strategy, once it knows which page a chunk is from.
    page: NotRequired[int | None]


@dataclass
class Chunk:
    page_content: str
    metadata: ChunkMetadata


@dataclass
class Page:
    text: str
    # Counted from 1. None for formats without pages, such as Markdown.
    number: int | None


@dataclass
class IngestionFile:
    pages: list[Page]
    file_name: str
    file_id: str
