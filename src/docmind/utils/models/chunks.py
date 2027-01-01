from dataclasses import dataclass
from uuid import UUID


@dataclass(slots=True, frozen=True)
class ChunkMatch:
    content: str
    distance: float
    file_id: UUID
    file_name: str
    chunk_id: UUID
    page: int | None
