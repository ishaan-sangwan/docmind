from sqlalchemy import select

from docmind.db.data_models import User as DBUser
from docmind.utils import User

from ._base import BaseService


class UsersService(BaseService):
    async def create_user(self, user: User) -> User:
        model_user = DBUser(name=user.name, password=user.password, email=user.email)

        self._session.add(model_user)
        await self._session.commit()
        await self._session.flush()
        user.id = str(model_user.id)
        return user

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
