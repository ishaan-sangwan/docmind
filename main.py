import argparse
import asyncio
import contextlib

from httpx import AsyncClient

from docmind.app import create_app
from docmind.config.settings import settings
from docmind.db.services.chunks import ChunksService
from docmind.db.services.files import FilesService
from docmind.db.session import make_engine, make_sessionmaker
from packages.logging import get_logger
from packages.message_queue import init_message_queue
from packages.message_queue.schema import Task
from packages.storage.factory import get_service
from rag_injestions import IngestionPipeline
from rag_injestions.chunking_strategies.recursive import RecursiveChunking

logger = get_logger(__name__)


def get_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--query", action="store", default=None)

    return parser.parse_args()


app = create_app()


async def ingest(task: Task) -> None:
    engine = make_engine(settings.POSTGRES_URL)
    session_maker = make_sessionmaker(engine)
    async with session_maker() as session:
        file_service = FilesService(session=session)
        chunks_service = ChunksService(session=session)
        storage_service = get_service()
        async with AsyncClient() as http_client:
            strategy = RecursiveChunking()
            pipeline = IngestionPipeline(
                file_service=file_service,
                storage_service=storage_service,
                http_client=http_client,
                embedder_type=settings.EMBEDDER_TYPE,
                chunk_service=chunks_service,
            )
            pipeline.add_chunking_strategy(strategy)
            if task.args.get("file_id"):
                await pipeline.ingest_file(task.args["file_id"])
                logger.info("ingestion complete")


async def query(query: str):
    from docmind.db.services.chunks import ChunksService
    from rag_injestions.embedder.factory import get_embedder
    from rag_injestions.embedder.schema import QueryEmbedding

    engine = make_engine(settings.POSTGRES_URL)
    session_maker = make_sessionmaker(engine)
    async with session_maker() as session:
        chunks_service = ChunksService(session)
        embedder = get_embedder(settings.EMBEDDER_TYPE)()
        embedding = await embedder.embedd_query(query)
        query_embedding = QueryEmbedding(vector=embedding)
        output = await chunks_service.query(query_embedding=query_embedding)
        print(len(output))
        with open("output.txt", "w") as f:
            f.writelines([o[0] for o in output])


async def run_worker() -> None:
    service = await init_message_queue()
    if service:
        await service.subcribe_and_run("ingestion", ingest)


if __name__ == "__main__":
    args = get_args()
    print(args)
    if args.query:
        asyncio.run(query(args.query))

    elif args.worker:
        with contextlib.suppress(KeyboardInterrupt):
            asyncio.run(run_worker())
