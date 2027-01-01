from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from docmind.config.settings import StorageServices


class StorageService(ABC):
    @abstractmethod
    def upload_file_bytes(self, filename: str, bucket_name: str) -> tuple[str, str]: ...

    @abstractmethod
    def download_file(self, key: str) -> str: ...


StorageRegistery: dict[StorageServices, type[StorageService]] = {}


def register_storage[T: StorageService](
    service_type: StorageServices,
) -> Callable[[type[T]], type[T]]:
    def decorator(cls: type[T]) -> type[T]:
        StorageRegistery[service_type] = cls
        return cls

    return decorator
