from enum import StrEnum

from fastapi import APIRouter

from .auth import auth_router
from .chat import chat_router
from .files import files_router
from .upload.router import upload_router
from .users import router as user_router


class HealthStatus(StrEnum):
    OK = "ok"


v1_router = APIRouter(prefix="/v1")
v1_router.include_router(auth_router)
v1_router.include_router(upload_router)
v1_router.include_router(user_router)
v1_router.include_router(files_router)
v1_router.include_router(chat_router)
