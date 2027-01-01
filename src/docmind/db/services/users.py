from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from docmind.db.data_models import User as DBUser
from docmind.utils import User
from packages.auth.passwords import hash_password, verify_password

from ._base import BaseService


class EmailTaken(Exception):
    pass


class UsersService(BaseService):
    async def create_user(self, user: User) -> User:
        if user.email is None or user.password is None:
            raise ValueError("email and password are required")
        email = user.email.lower()
        if await self._get_by_email(email):
            raise EmailTaken
        model_user = DBUser(
            name=user.name, password=await hash_password(user.password), email=email
        )

        self._session.add(model_user)
        try:
            await self._session.commit()
        except IntegrityError as e:
            # A concurrent signup took the email after the check above.
            await self._session.rollback()
            raise EmailTaken from e
        return User(name=user.name, email=email, id=str(model_user.id))

    async def authenticate(self, email: str, password: str) -> User | None:
        """Return the active user these credentials belong to, if any."""
        user = await self._get_by_email(email)
        if not await verify_password(password, user.password if user else None):
            return None
        if user is None or not user.active:
            return None
        return User(name=user.name or "default user", email=user.email, id=str(user.id))

    async def _get_by_email(self, email: str) -> DBUser | None:
        query = select(DBUser).where(func.lower(DBUser.email) == email.strip().lower())
        return (await self._session.scalars(query)).first()

    async def list_users(self) -> list[User]:
        query = select(DBUser).where(DBUser.active)
        query_result = await self._session.scalars(query)
        return [
            User(name=i.name if i.name else "default user", email=i.email, id=str(i.id))
            for i in query_result.all()
        ]

    async def get_user(self, id: str) -> User | None:
        query = select(DBUser).where(DBUser.id == id)
        query_result = await self._session.scalar(query)
        if query_result:
            return User(
                name=query_result.name if query_result.name else "default user",
                email=query_result.email,
                id=str(query_result.id),
            )
        else:
            return None

    async def delete_user(self, id: str) -> None:
        query = select(DBUser).where(DBUser.id == id)
        user = await self._session.scalar(query)
        if user:
            user.active = False
            self._session.add(user)
            await self._session.commit()
