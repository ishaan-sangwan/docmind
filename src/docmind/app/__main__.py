from logging import getLogger

from fastapi import APIRouter, FastAPI

from src.docmind.app.api.v1 import router as v1_router
from src.docmind.config.settings import settings

logger = getLogger(name=__name__)
app = FastAPI()


url: str = "/api" if not settings.BACKEND_BASE_URL else settings.BACKEND_BASE_URL

logger.debug(f"{url=}")
api_router = APIRouter(prefix=url)


app.include_router(api_router)
app.include_router(v1_router)
