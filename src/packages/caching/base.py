from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any

from .enums import CachingServices


class CachingService(ABC):
    def __init__(
        self,
        namespace: str | None = None,
        expiry: int | None = None,
    ):
        self.namespace = namespace
        self.expiry = expiry

    @abstractmethod
    def _make_key(self, prefix: str, *args: Any, **kwargs: Any) -> str:
        """Build a deterministic cache key from prefix and function arguments."""
        ...

    @abstractmethod
    async def get(self, key: str) -> tuple[bool, Any]:
        """Return (True, value) on hit, or (False, None) on miss."""
        ...

    @abstractmethod
    async def set(self, key: str, value: Any, expiry: int | None = None) -> None:
        """Store value under key with optional TTL in seconds."""
        ...


CachingRegistery: dict[str, type[CachingService]] = dict()


def register[T: CachingService](
    service_type: CachingServices,
) -> Callable[[type[T]], type[T]]:
    def wrapper(cls: type[T]) -> type[T]:
        CachingRegistery[service_type] = cls
        return cls

    return wrapper
