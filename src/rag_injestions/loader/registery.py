from collections.abc import Callable

from ..base import Loader
from .schema import FileTypes

_LOADER_REGISTERY: dict[FileTypes, type[Loader]] = dict()


def register(file_type: FileTypes) -> Callable[[type[Loader]], type[Loader]]:
    def wrapper(cls: type[Loader]):
        _LOADER_REGISTERY[file_type] = cls
        return cls

    return wrapper
