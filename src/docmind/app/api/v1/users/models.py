from pydantic import BaseModel


class User(BaseModel):
    id: str | None
    name: str | None
    email: str | None
    password: str | None


class CreateUser(BaseModel):
    name: str
    email: str
    password: str


class ResponseUser(BaseModel):
    name: str | None
    email: str | None
    id: str
