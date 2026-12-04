
from fastapi import APIRouter


router = APIRouter(prefix="v1")
@router.get(path="/health")
def healthz():
    return "ok"
