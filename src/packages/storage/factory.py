from typing import Annotated

from fastapi import Depends

from docmind.config.settings import StorageServices, settings

from . import s3_service  # noqa: F401  (importing it registers S3StorageService)
from .base import StorageRegistery, StorageService


class StorageServiceFactory:
    def __call__(self) -> StorageService:
        storage_type: StorageServices = settings.STORAGE_SERVICE
        return StorageRegistery[storage_type]()


def get_service() -> StorageService:
    return StorageServiceFactory()()


StorageDepends = Annotated[StorageService, Depends(get_service)]
