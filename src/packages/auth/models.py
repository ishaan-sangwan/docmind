from uuid import UUID

from pydantic import BaseModel


class AuthUser(BaseModel):
    id: UUID
