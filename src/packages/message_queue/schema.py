from enum import StrEnum

from pydantic import BaseModel


class Task(BaseModel):
    args: dict[str, str]


class MessageQueueServices(StrEnum):
    RABBIT_MQ = "rabbit"
