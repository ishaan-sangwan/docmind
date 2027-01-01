from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import Index, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base

if TYPE_CHECKING:
    from .files import File


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str | None] = mapped_column()
    email: Mapped[str | None] = mapped_column()
    password: Mapped[str] = mapped_column()

    active: Mapped[bool] = mapped_column(default=True, server_default=true())

    files: Mapped[File] = relationship(back_populates="user")

    __table_args__ = (Index("uq_users_email_lower", func.lower(email), unique=True),)
