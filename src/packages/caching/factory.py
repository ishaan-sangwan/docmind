from docmind.config.settings import settings

from . import null, redis  # noqa: F401  (importing them registers the services)
from .base import CachingRegistery, CachingService


class CachingServiceNotSupported(Exception):
    pass


def get_caching_service() -> type[CachingService]:
    service = CachingRegistery.get(settings.CACHING_SERVICE)
    if service is None:
        msg = f"caching service {settings.CACHING_SERVICE!r} is not supported"
        raise CachingServiceNotSupported(msg)
    return service
