from pathlib import Path

from ..schema import IngestionFile
from ..utils import import_all_integrations
from .registery import _LOADER_REGISTERY


class FileTypeNotSupported(Exception):
    pass


import_all_integrations(Path(__file__).resolve(), __package__)


def load(file_path: Path, file_id: str) -> IngestionFile:
    file_type = file_path.suffix.lstrip(".").lower()
    loader = _LOADER_REGISTERY.get(file_type)
    if not loader:
        msg = f"{file_type} is not yet supported"
        raise FileTypeNotSupported(msg)
    return loader().load(file_path=file_path, file_id=file_id)
