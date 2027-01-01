from collections.abc import Awaitable, Callable
from functools import wraps
from typing import ParamSpec, TypeVar, cast

from packages.logging import get_logger

from .factory import get_caching_service

T = TypeVar("T")
P = ParamSpec("P")

logger = get_logger()


def cache(
    *, prefix: str | None = None, expiry: int | None = None
) -> Callable[[Callable[P, Awaitable[T]]], Callable[P, Awaitable[T]]]:
    def decorator(func: Callable[P, Awaitable[T]]) -> Callable[P, Awaitable[T]]:
        service = get_caching_service()(namespace=prefix)
        logger.debug(f"using {service=}")
        key_prefix = (
            prefix or service.namespace or f"{func.__module__}.{func.__qualname__}"
        )
        ttl = expiry if expiry is not None else service.expiry

        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            key = service._make_key(key_prefix, *args, **kwargs)
            hit, value = await service.get(key)
            if hit:
                return cast(T, value)
            result = await func(*args, **kwargs)
            await service.set(key, result, expiry=ttl)
            return result

        return wrapper

    return decorator
