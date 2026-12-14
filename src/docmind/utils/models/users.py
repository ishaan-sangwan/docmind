from dataclasses import dataclass, field


@dataclass(slots=True)
class User:
    name: str = field(default="default username")
    email: str | None = None
    password: str | None = None
    id: str | None = None
    active: bool = True
