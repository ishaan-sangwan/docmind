import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from enum import StrEnum

from fastapi import APIRouter, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from docmind.app.api.v1 import v1_router
from docmind.app.deps import SessionDep
from docmind.config.settings import Settings
from docmind.db.session import make_engine, make_sessionmaker
from packages.caching.enums import CachingServices
from packages.caching.redis import close_redis, init_redis
from packages.message_queue import close_message_queue, init_message_queue

logger = logging.getLogger(__name__)


class HealthStatus(StrEnum):
    OK = "ok"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = make_engine(settings.POSTGRES_URL)
        app.state.sessionmaker = make_sessionmaker(engine)
        if settings.CACHING_SERVICE == CachingServices.REDIS:
            await init_redis(settings.REDIS_URL)
        await init_message_queue()
        yield
        await close_message_queue()
        await close_redis()
        await engine.dispose()

    app = FastAPI(lifespan=lifespan)
    app.state.settings = settings

    @app.get(path="/healthz")
    def healthz() -> HealthStatus:
        return HealthStatus.OK

    @app.get(path="/readyz")
    async def readyz(session: SessionDep) -> HealthStatus:
        try:
            await session.execute(text("SELECT 1"))
        except (OperationalError, OSError) as err:
            # asyncpg raises a bare OSError when the connection is refused.
            raise HTTPException(status_code=503) from err
        return HealthStatus.OK

    api_router = APIRouter(prefix=settings.BACKEND_BASE_URL or "/api")
    api_router.include_router(v1_router)  # nest first...
    app.include_router(api_router)  # ...then attach
    return app
