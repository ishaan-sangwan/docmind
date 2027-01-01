from langchain_community.embeddings.minimax import MiniMaxEmbeddings

from docmind.config.settings import settings

from ...schema import Chunk
from ..base import Embedder
from ..registery import register
from ..schema import EmbedderType, Embedding


@register(EmbedderType.MINIMAX)
class MiniMaxEmbedder(Embedder):
    def __init__(self) -> None:
        self._model = MiniMaxEmbeddings(
            model="embo-01",
            api_key=settings.MINIMAX_API_KEY,
            group_id=settings.MINIMAX_GROUP_ID,
            endpoint_url="https://api.minimax.io/v1/embeddings",
        )

    async def embedd(self, chunks: list[Chunk]) -> list[Embedding]:
        vectors = await self._model.aembed_documents([c.page_content for c in chunks])
        return [
            Embedding(
                vector=vector,
                file_id=chunk.metadata["file_id"],
                content=chunk.page_content,
                page=chunk.metadata.get("page"),
            )
            for vector, chunk in zip(vectors, chunks, strict=True)
        ]

    async def embedd_query(self, query: str) -> list[float]:
        return await self._model.aembed_query(query)
