from fastapi import FastAPI, APIRouter
from src.docmind.config.settings import settings


app = FastAPI()


url : str = "/api" if not settings.BACKEND_BASE_URL  else settings.BACKEND_BASE_URL
api_router = APIRouter(prefix=url)


app.include_router(api_router)
