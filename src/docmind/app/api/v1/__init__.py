from enum import StrEnum

from fastapi import APIRouter

from .upload.router import upload_router


class HealthStatus(StrEnum):
    OK = "ok"


v1_router = APIRouter(prefix="/v1")
v1_router.include_router(upload_router)
