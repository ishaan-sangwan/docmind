from collections.abc import Callable

from ..base import Loader
from .schema import FileTypes

_LOADER_REGISTERY: dict[str, type[Loader]] = dict()


def register[T: Loader](file_type: FileTypes) -> Callable[[type[T]], type[T]]:
    def wrapper(cls: type[T]) -> type[T]:
        _LOADER_REGISTERY[file_type] = cls
        return cls

    return wrapper
