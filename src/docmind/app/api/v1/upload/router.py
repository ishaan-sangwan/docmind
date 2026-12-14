from fastapi import APIRouter

from docmind.app.deps import FilesDeps
from docmind.config.settings import settings
from docmind.packages.auth import UserDeps
from docmind.packages.storage import StorageDepends

from .models import UploadFile

upload_router = APIRouter(prefix="/upload", tags=["upload"])


@upload_router.post(path="/")
async def upload(
    upload_file: UploadFile,
    storage_service: StorageDepends,
    files_service: FilesDeps,
    user: UserDeps,
) -> str:
    presigned_url, key = storage_service.upload_file_bytes(
        filename=upload_file.filename, bucket_name=settings.S3_BUCKET
    )
    await files_service.create_file(upload_file.filename, user_id=user.id, key=key)

    return presigned_url
