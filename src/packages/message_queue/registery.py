from collections.abc import Callable

from .base import MQService
from .schema import MessageQueueServices

_MESSAGE_QUEUE_REGISTERY: dict[MessageQueueServices, type[MQService]] = dict()


def register(service_type: MessageQueueServices) -> Callable:
    def wrapper(cls):
        _MESSAGE_QUEUE_REGISTERY[service_type] = cls
        return cls

    return wrapper
