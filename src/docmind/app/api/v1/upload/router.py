from fastapi import APIRouter

from docmind.config.settings import settings
from docmind.packages.storage import StorageDepends

from .models import UploadFile

upload_router = APIRouter(prefix="/upload")


@upload_router.post(path="/")
def upload(upload_file: UploadFile, storage_service: StorageDepends) -> str:
    presigned_url = storage_service().upload_file_bytes(
        filename=upload_file.filename, bucket_name=settings.S3_BUCKET
    )
    return presigned_url
