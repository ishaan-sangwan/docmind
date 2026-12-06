from enum import StrEnum

from fastapi import APIRouter


class HealthStatus(StrEnum):
    OK = "ok"


v1_router = APIRouter(prefix="/v1")
