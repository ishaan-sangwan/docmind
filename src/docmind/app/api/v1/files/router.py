from fastapi import APIRouter, HTTPException

from docmind.app.deps import FilesDeps
from docmind.db.services.files import FileNotFound
from docmind.packages.storage import StorageDepends

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/")
async def list_files(files_service: FilesDeps) -> list:
    result = await files_service.list_files()
    return result


@router.get("/{id}")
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
