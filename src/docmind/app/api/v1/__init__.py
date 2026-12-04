from enum import StrEnum

from fastapi import APIRouter
from sqlalchemy import text

from src.docmind.app.deps import SessionDep


class HealthStatus(StrEnum):
    OK = "ok"


router = APIRouter(prefix="/v1")


@router.get(path="/health")
def healthz() -> HealthStatus:
    return HealthStatus.OK


@router.get(path="/readyz")
async def readyz(session: SessionDep) -> HealthStatus:
    await session.execute(text("SELECT 1"))
    return HealthStatus.OK
