from docmind.config.settings import settings

from .base import CachingRegistery, CachingService


def get_caching_service() -> type[CachingService]:
    return CachingRegistery.get(settings.CACHING_SERVICE)
