import importlib
from pathlib import Path
from typing import Annotated

from fastapi import Depends

from docmind.config.settings import settings

from .base import MQService
from .registery import _MESSAGE_QUEUE_REGISTERY


def import_all_in_dir() -> None:
    current_file = Path(__file__).resolve()
    current_dir = current_file.parent

    for file_path in current_dir.glob("*py"):
        if file_path == current_file or file_path.name == "__init__.py":
            continue
        module_name = file_path.stem
        if __package__:
            importlib.import_module(f".{module_name}", package=__package__)
        else:
            importlib.import_module(module_name)


import_all_in_dir()

# One service (and connection) per process. Set by init_message_queue() from
# the app lifespan or a worker entrypoint.
_message_queue: MQService | None = None


async def init_message_queue() -> MQService | None:
    global _message_queue
    service_cls = _MESSAGE_QUEUE_REGISTERY.get(settings.MESSAGE_QUEUE_SERVICE)
    if service_cls is None:
        return None
    _message_queue = service_cls()
    await _message_queue.connect()  # fail fast if the broker is unreachable
    return _message_queue


async def close_message_queue() -> None:
    global _message_queue
    if _message_queue is not None:
        await _message_queue.close()
        _message_queue = None


def get_message_queue() -> MQService | None:
    return _message_queue


MessageQueueDeps = Annotated[MQService, Depends(get_message_queue)]
