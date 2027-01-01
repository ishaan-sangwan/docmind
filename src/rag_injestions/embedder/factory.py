from pathlib import Path

from packages.logging import get_logger

from ..utils import import_all_integrations
from .base import Embedder
from .registery import _EMBEDDER_REGISTERY

logger = get_logger()

import_all_integrations(Path(__file__).resolve(), __package__)


class EmbedderNotSupported(Exception):
    pass


def get_embedder(embedding_type: str) -> type[Embedder]:
    logger.debug(f"{_EMBEDDER_REGISTERY}")
    embedder = _EMBEDDER_REGISTERY.get(embedding_type)
    if not embedder:
        msg = f"embedder of type {embedding_type} is not yet supported"
        raise EmbedderNotSupported(msg)
    return embedder
