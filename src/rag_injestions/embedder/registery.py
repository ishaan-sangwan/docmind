from collections.abc import Callable

from .base import Embedder
from .schema import EmbedderType

_EMBEDDER_REGISTERY: dict[str, type[Embedder]] = dict()


def register[T: Embedder](
    embedder_type: EmbedderType,
) -> Callable[[type[T]], type[T]]:
    def wrapper(cls: type[T]) -> type[T]:
        _EMBEDDER_REGISTERY[embedder_type] = cls
        return cls

    return wrapper
