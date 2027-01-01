import json
from typing import Any

from redis.asyncio import Redis

from .base import CachingService, register
from .enums import CachingServices

# One client per process. Set by init_redis() from the app lifespan.
# Never `from ... import redis_client`: that copies the value at import time.
redis_client: Redis | None = None


async def init_redis(url: str) -> None:
    global redis_client
    redis_client = Redis.from_url(url, decode_responses=True)
    await redis_client.ping()  # fail fast at startup if Redis is unreachable


async def close_redis() -> None:
    global redis_client
    if redis_client is not None:
        await redis_client.aclose()
        redis_client = None


def get_redis() -> Redis:
    if redis_client is None:
        raise RuntimeError("Redis not initialised: call init_redis() at startup")
    return redis_client


@register(CachingServices.REDIS)
class RedisCache(CachingService):
    """Cache an async function's result in Redis.

    Use with `cache` from .base. On a FastAPI route, put it *below* @router.get:

        @router.get("/{id}")
        @cache(RedisCache(key_params=("id",)), prefix="files", expiry=60)
        async def download_file(id: str, svc: FilesDeps) -> str: ...
    """

    def __init__(
        self,
        namespace: str | None = None,
        expiry: int | None = 300,
        key_params: tuple[str, ...] | None = None,
    ):
        super().__init__(namespace=namespace, expiry=expiry)
        self.key_params = key_params

    @property
    def redis(self) -> Redis:
        # Looked up on every call, so it sees the client created at startup.
        return get_redis()

    def _make_key(self, prefix: str, *args: Any, **kwargs: Any) -> str:
        # FastAPI passes injected services as kwargs too; keep them out of the key.
        if self.key_params is not None:
            items = [(k, kwargs.get(k)) for k in self.key_params]
        else:
            items = sorted(
                (k, v)
                for k, v in kwargs.items()
                if isinstance(v, str | int | float | bool | None)
            )
        args_part = ":".join(map(str, args))
        kwargs_part = ":".join(f"{k}={v}" for k, v in items)
        return ":".join(p for p in (prefix, args_part, kwargs_part) if p)

    async def get(self, key: str) -> tuple[bool, Any]:
        raw = await self.redis.get(key)
        if raw is None:
            return False, None
        return True, json.loads(raw)

    async def set(self, key: str, value: Any, expiry: int | None = None) -> None:
        payload = json.dumps(value)
        if expiry is not None:
            await self.redis.setex(key, expiry, payload)
        else:
            await self.redis.set(key, payload)
