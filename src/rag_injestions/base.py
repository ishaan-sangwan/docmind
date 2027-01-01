from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

import httpx
import numpy as np

from docmind.db.services.chunks import ChunksService
from docmind.db.services.files import FilesService
from packages.logging import get_logger
from packages.storage import StorageService

from .embedder import get_embedder
from .schema import Chunk, ChunkMetadata, IngestionFile, Page

logger = get_logger(__file__)

DOWNLOAD_CHUNK_SIZE = 1024 * 1024


class ChunkingStrategy(ABC):
    @abstractmethod
    def chunk(self, pages: list[Page], metadata: ChunkMetadata) -> list[Chunk]: ...


class Loader(ABC):
    @abstractmethod
    def load(self, file_path: Path, file_id: str) -> IngestionFile: ...


class IngestionPipeline:
    def __init__(
        self,
        file_service: FilesService,
        storage_service: StorageService,
        http_client: httpx.AsyncClient,
        embedder_type: str,
        chunk_service: ChunksService,
    ):
        self._chunk_service = chunk_service
        self._chunking_strategies: list[ChunkingStrategy] = list()
        self._file_service = file_service
        self._storage_service = storage_service
        self._http_client = http_client
        self._embedder = get_embedder(embedder_type)()

    def add_chunking_strategy(self, chunking_strategy: ChunkingStrategy) -> None:
        self._chunking_strategies.append(chunking_strategy)

    @asynccontextmanager
    async def _download_file(self, file_key: str) -> AsyncIterator[Path]:
        """Download a stored file to a temp dir that is removed when the block exits."""
        presigned_url = self._storage_service.download_file(file_key)
        logger.debug(f"{presigned_url=}")

        with TemporaryDirectory(prefix="docmind-ingest-") as temp_dir:
            dest = Path(temp_dir) / Path(file_key).name

            async with self._http_client.stream("GET", presigned_url) as response:
                response.raise_for_status()
                with dest.open("wb") as file:
                    async for chunk in response.aiter_bytes(
                        chunk_size=DOWNLOAD_CHUNK_SIZE
                    ):
                        file.write(chunk)

            yield dest

    async def ingest_file(self, file_id: str) -> None:
        from .loader import load

        file_data = await self._file_service.get_file(file_id)
        logger.debug(f"{file_data}")
        async with self._download_file(file_data.key) as file_path:
            loaded_file: IngestionFile = load(file_path, file_data.id)
            all_embeddings = []
            for strategy in self._chunking_strategies:
                meta_data: ChunkMetadata = {
                    "file_name": loaded_file.file_name,
                    "file_id": UUID(loaded_file.file_id),
                }
                chunks = strategy.chunk(loaded_file.pages, meta_data)
                logger.debug(f"{len(chunks)=}")
                embeddings = await self._embedder.embedd(chunks)
                logger.debug(f"{np.array(embeddings[0].vector).shape}")
                all_embeddings.extend(embeddings)
            await self._chunk_service.replace_chunks(file_data.id, all_embeddings)
