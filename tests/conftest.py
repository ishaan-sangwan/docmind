import os
from collections.abc import AsyncIterator, Iterator

# Environment variables win over .env, so tests never touch the real Redis or
# RabbitMQ. Must run before docmind is imported: settings load at import time.
os.environ["CACHING_SERVICE"] = "null"
os.environ["MESSAGE_QUEUE_SERVICE"] = ""

import pytest
from alembic import command
from alembic.config import Config
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from testcontainers.community.postgres import PostgresContainer

from docmind.app import create_app
from docmind.config.settings import Settings

DEAD_DB = "postgresql+asyncpg://x:x@localhost:1/x"

os.environ.setdefault("TESTCONTAINERS_RYUK_DISABLED", "true")


async def make_client(database_url: str) -> AsyncIterator[AsyncClient]:
    app = create_app(Settings(POSTGRES_URL=database_url))
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


@pytest.fixture
async def dead_db_client() -> AsyncIterator[AsyncClient]:
    async for client in make_client(DEAD_DB):
        yield client


@pytest.fixture(scope="session")
def pg_url() -> Iterator[str]:
    with PostgresContainer("pgvector/pgvector:pg17", driver="asyncpg") as pg:
        url = pg.get_connection_url()
        cfg = Config("alembic.ini")
        cfg.set_main_option("sqlalchemy.url", url)
        command.upgrade(cfg, "head")
        yield url


@pytest.fixture
async def client(pg_url: str) -> AsyncIterator[AsyncClient]:
    async for c in make_client(pg_url):
        yield c
