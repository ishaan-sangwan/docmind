from contextlib import asynccontextmanager
from logging import getLogger

from fastapi import APIRouter, FastAPI

from src.docmind.app.api.v1 import router as v1_router
from src.docmind.config.settings import settings
from src.docmind.db.session import make_engine, make_sessionmaker

logger = getLogger(name=__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = make_engine(settings.POSTGRES_URL)
    app.state.sessionmaker = make_sessionmaker(engine)
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)
url: str = "/api" if not settings.BACKEND_BASE_URL else settings.BACKEND_BASE_URL

logger.debug(f"{url=}")
api_router = APIRouter(prefix=url)


app.include_router(api_router)
app.include_router(v1_router)
