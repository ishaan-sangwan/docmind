from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from docmind.config.settings import StorageServices


class StorageService(ABC):
    @abstractmethod
    def upload_file_bytes(self, filename: str, bucket_name: str) -> tuple[str, str]: ...

    @abstractmethod
    def download_file(self, key: str) -> str: ...


StorageRegistery: dict[StorageServices, type[StorageService]] = {}


def register_storage(service_type: StorageServices):
    def decorator(cls):
        StorageRegistery[service_type] = cls

    return decorator
