from collections.abc import Callable

from .base import MQService
from .schema import MessageQueueServices

_MESSAGE_QUEUE_REGISTERY: dict[str, type[MQService]] = dict()


def register[T: MQService](
    service_type: MessageQueueServices,
) -> Callable[[type[T]], type[T]]:
    def wrapper(cls: type[T]) -> type[T]:
        _MESSAGE_QUEUE_REGISTERY[service_type] = cls
        return cls

    return wrapper
