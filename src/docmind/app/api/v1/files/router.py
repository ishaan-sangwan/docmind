from fastapi import APIRouter, HTTPException

from docmind.app.deps import FilesDeps
from docmind.db.services.files import FileNotFound
from docmind.utils.models.files import FileList
from packages.caching.decorator import cache
from packages.logging import get_logger
from packages.message_queue import MessageQueueDeps, Task
from packages.storage import StorageDepends

logger = get_logger(__file__)

router = APIRouter(
    prefix="/files",
    tags=["files"],
    # dependencies=[Depends(get_user)]
)


@router.get("/")
async def list_files(files_service: FilesDeps) -> list[FileList]:
    result = await files_service.list_files()
    return result


@router.get("/{id}")
@cache(prefix="files", expiry=300)
async def download_file(
    id: str, file_service: FilesDeps, storage_service: StorageDepends
) -> str:
    try:
        file = await file_service.get_file(id)
        if file.key:
            url = storage_service.download_file(key=file.key)
        else:
            raise FileNotFound
        return url

    except FileNotFound as e:
        raise HTTPException(status_code=404, detail="file not found") from e


@router.post("/publish")
async def publish_file(
    id: str, file_service: FilesDeps, message_service: MessageQueueDeps
) -> None:
    logger.info(f"publishing {id=}")
    await message_service.create_task("ingestion", Task(args={"file_id": id}))
    await file_service.mark_file_published(id)
