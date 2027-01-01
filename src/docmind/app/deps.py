from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from docmind.db.services.chat import ChatService
from docmind.db.services.files import FilesService
from docmind.db.services.users import UsersService


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessionmaker() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_files_service(session: SessionDep) -> FilesService:
    return FilesService(session)


FilesDeps = Annotated[FilesService, Depends(get_files_service)]


def get_users_service(session: SessionDep) -> UsersService:
    return UsersService(session)


UserDeps = Annotated[UsersService, Depends(get_users_service)]


def get_chat_service(session: SessionDep) -> ChatService:
    return ChatService(session)


ChatDeps = Annotated[ChatService, Depends(get_chat_service)]
