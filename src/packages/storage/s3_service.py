from typing import TYPE_CHECKING

import boto3
from botocore.config import Config

from docmind.config.settings import StorageServices, settings

from .base import StorageService, register_storage

if TYPE_CHECKING:
    from mypy_boto3_s3.client import S3Client


@register_storage(StorageServices.AWS)
class S3StorageService(StorageService):
    def __init__(
        self,
    ) -> None:
        client = boto3.client(
            "s3",
            endpoint_url=settings.S3STORAGEURL,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            # SigV4 signs for a region, so one is always needed.
            region_name=settings.AWS_REGION or "us-east-1",
            # The older SigV2 signs Content-Type, which browsers add to uploads
            # themselves, so every upload of a typed file was refused.
            config=Config(signature_version="s3v4"),
        )

        self._client: S3Client = client

    def generate_object_key(self, filename: str) -> str:
        return f"rag_storage/{filename}"

    def upload_file_bytes(
        self,
        filename: str,
        bucket_name: str,
    ) -> tuple[str, str]:
        key = self.generate_object_key(filename)
        url = self._client.generate_presigned_url(
            "put_object", Params={"Bucket": bucket_name, "Key": key}, ExpiresIn=900
        )
        return url, key

    def download_file(self, key: str) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.S3_BUCKET, "Key": key},
            ExpiresIn=1800,
        )
