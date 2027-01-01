from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .users import User


@dataclass(slots=True)
class FileList:
    id: str
    name: str | None
    key: str
    user_id: str
    published: bool


@dataclass(slots=True)
class File:
    id: str | None
    name: str
    key: str
    user: User
