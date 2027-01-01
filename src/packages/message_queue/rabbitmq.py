import asyncio

import aio_pika
from aio_pika.abc import (
    AbstractIncomingMessage,
    AbstractRobustChannel,
    AbstractRobustConnection,
)
from pydantic import ValidationError

from docmind.config.settings import settings
from packages.logging import get_logger

from .base import MQService, TaskRunner
from .registery import register
from .schema import MessageQueueServices, Task

logger = get_logger()


@register(MessageQueueServices.RABBIT_MQ)
class RabbitMQService(MQService):
    def __init__(self, url: str | None = None):
        self._url = url or settings.RABBIT_MQ_URL
        self._connection: AbstractRobustConnection | None = None
        self._channel: AbstractRobustChannel | None = None

    async def connect(self) -> None:
        if self._connection is not None and not self._connection.is_closed:
            return
        self._connection = await aio_pika.connect_robust(self._url)
        self._channel = await self._connection.channel()
        await self._channel.set_qos(prefetch_count=1)

    async def close(self) -> None:
        if self._connection is not None:
            await self._connection.close()
        self._connection = None
        self._channel = None

    async def _get_channel(self) -> AbstractRobustChannel:
        if self._channel is None:
            await self.connect()
        assert self._channel is not None
        return self._channel

    async def create_task(self, queue_name: str, task: Task) -> None:
        channel = await self._get_channel()
        await channel.declare_queue(queue_name, durable=True)
        message = aio_pika.Message(
            body=task.model_dump_json().encode(),
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        logger.debug(f"{message=}")
        await channel.default_exchange.publish(message, routing_key=queue_name)

    async def subcribe_and_run(self, queue_name: str, runner: TaskRunner) -> None:
        channel = await self._get_channel()
        queue = await channel.declare_queue(queue_name, durable=True)
        logger.info(f"{queue_name=}")

        async def on_message(message: AbstractIncomingMessage) -> None:
            try:
                task = Task.model_validate_json(message.body)
            except ValidationError as exc:
                # Malformed payloads can never succeed: drop them without a traceback.
                logger.warning(
                    "Rejecting malformed message on %r (body=%r): %s",
                    queue_name,
                    message.body[:200],
                    exc.errors(include_url=False),
                )
                await message.reject(requeue=False)
                return

            # Acks on success, rejects (no requeue) if runner raises.
            async with message.process(requeue=False):
                await runner(task)

        await queue.consume(on_message)
        try:
            await asyncio.Future()  # run until cancelled
        finally:
            await self.close()
