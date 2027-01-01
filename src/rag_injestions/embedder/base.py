from abc import ABC, abstractmethod

from ..schema import Chunk
from .schema import Embedding


class Embedder(ABC):
    @abstractmethod
    async def embedd(self, chunks: list[Chunk]) -> list[Embedding]: ...

    @abstractmethod
    async def embedd_query(self, query: str) -> list[float]: ...
