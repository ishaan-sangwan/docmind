from typing import Any

from .base import CachingService, register
from .enums import CachingServices


@register(CachingServices.NULL)
class NullCache(CachingService):
    """Caches nothing: every lookup is a miss."""

    def _make_key(self, prefix: str, *args: Any, **kwargs: Any) -> str:
        return prefix

    async def get(self, key: str) -> tuple[bool, Any]:
        return False, None

    async def set(self, key: str, value: Any, expiry: int | None = None) -> None:
        return None
