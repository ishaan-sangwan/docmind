from enum import StrEnum

from fastapi import APIRouter


class HealthStatus(StrEnum):
    OK = "ok"


router = APIRouter(prefix="/v1")


@router.get(path="/health")
def healthz() -> HealthStatus:
    return HealthStatus.OK
