from typing import TYPE_CHECKING

from sqlalchemy import asc, delete, select

from packages.logging import get_logger

from ..data_models.chunks import DocumentChunk
from ..data_models.files import File
from ._base import BaseService

if TYPE_CHECKING:
    from docmind.utils.models.chunks import ChunkMatch
    from rag_injestions.embedder import Embedding, QueryEmbedding


logger = get_logger(__file__)


class ChunksService(BaseService):
    async def replace_chunks(self, file_id: str, chunks: list[Embedding]) -> None:
        """Swap a file's chunks in one transaction, so republishing never duplicates them."""
        await self._session.execute(
            delete(DocumentChunk).where(DocumentChunk.file_id == file_id)
        )
        self._session.add_all(
            [
                DocumentChunk(
                    file_id=f.file_id,
                    chunk_index=idx,
                    content=f.content,
                    page=f.page,
                    embedding=f.vector,
                )
                for idx, f in enumerate(chunks)
            ]
        )
        await self._session.commit()

    async def query(
        self, query_embedding: QueryEmbedding, limit: int = 5
    ) -> list[ChunkMatch]:
        from docmind.utils.models.chunks import ChunkMatch

        distance = DocumentChunk.embedding.cosine_distance(query_embedding.vector)
        stmt = (
            select(DocumentChunk, File.name, distance.label("distance"))
            .join(File, File.id == DocumentChunk.file_id)
            .where(distance < 0.4)
            .order_by(asc(distance))
            .limit(limit)
        )
        result = (await self._session.execute(stmt)).all()
        final_result = [
            ChunkMatch(
                content=chunk.content,
                distance=dist,
                file_id=chunk.file_id,
                file_name=file_name or "untitled",
                chunk_id=chunk.id,
                page=chunk.page,
            )
            for chunk, file_name, dist in result
        ]
        logger.debug(f"{final_result}")
        return final_result
