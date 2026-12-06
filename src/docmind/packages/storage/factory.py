from typing import Annotated

from fastapi import Depends

from docmind.config.settings import StorageServices, settings

from .base import StorageRegistery, StorageService


class StorageServiceFactory:
    def __call__(self) -> StorageService:
        storage_type: StorageServices = settings.STORAGE_SERVICE
        return StorageRegistery[storage_type]


StorageDepends = Annotated[StorageService, Depends(StorageServiceFactory())]
