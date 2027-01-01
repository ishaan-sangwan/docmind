from langchain_google_genai import GoogleGenerativeAIEmbeddings

from docmind.config.settings import settings

from ...schema import Chunk
from ..base import Embedder
from ..registery import register
from ..schema import EmbedderType, Embedding

# The pgvector column and the query embeddings must use this same size.
EMBEDDING_DIMENSIONS = 768


@register(EmbedderType.GEMINI)
class GeminiEmbedder(Embedder):
    def __init__(self) -> None:
        self._model = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001",
            api_key=settings.GOOGLE_API_KEY,
            output_dimensionality=EMBEDDING_DIMENSIONS,
        )

    async def embedd(self, chunks: list[Chunk]) -> list[Embedding]:
        file_id = chunks[0].metadata.get("file_id")
        vectors = await self._model.aembed_documents(
            [c.page_content for c in chunks][:10]
        )
        return [
            Embedding(
                vector=vec,
                file_id=file_id,
                content=chunk.page_content,
                page=chunk.metadata.get("page"),
            )
            for vec, chunk in zip(vectors, chunks, strict=False)
        ]

    async def embedd_query(self, query: str) -> list[float]:
        vectors = await self._model.aembed_query(query)
        return vectors
