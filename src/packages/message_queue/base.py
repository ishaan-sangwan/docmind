from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable

from .schema import Task

TaskRunner = Callable[[Task], Awaitable[None]]


class MQService(ABC):
    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    async def create_task(self, queue_name: str, task: Task) -> None: ...

    @abstractmethod
    async def subcribe_and_run(self, queue_name: str, runner: TaskRunner) -> None:
        """Consume queue_name forever, awaiting runner for each task."""
        ...
