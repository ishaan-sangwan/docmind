from typing import Annotated

from pydantic import AfterValidator, BaseModel, StringConstraints

from packages.auth.passwords import MAX_PASSWORD_BYTES


def _fits_bcrypt(password: str) -> str:
    if len(password.encode()) > MAX_PASSWORD_BYTES:
        raise ValueError(f"password must be at most {MAX_PASSWORD_BYTES} bytes")
    return password


Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]
Password = Annotated[str, StringConstraints(min_length=8), AfterValidator(_fits_bcrypt)]


class User(BaseModel):
    id: str | None
    name: str | None
    email: str | None
    password: str | None


class CreateUser(BaseModel):
    name: str
    email: Email
    password: Password


class ResponseUser(BaseModel):
    name: str | None
    email: str | None
    id: str
