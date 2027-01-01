from .base import Embedder
from .schema import EmbedderType

_EMBEDDER_REGISTERY: dict[EmbedderType, type[Embedder]] = dict()


def register(embedder_type: EmbedderType):
    def wrapper(cls):
        _EMBEDDER_REGISTERY[embedder_type] = cls
        return cls

    return wrapper
