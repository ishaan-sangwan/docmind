from typing import TYPE_CHECKING

from sqlalchemy import select, update

from ...utils.models.chats import Chat as ChatClass
from ...utils.models.chats import ChatMessage as ChatMessageClass
from ..base import utcnow
from ..data_models.chat_messages import ChatMessage
from ..data_models.chats import Chat
from ._base import BaseService

if TYPE_CHECKING:
    from uuid import UUID


class ChatNotFound(Exception):
    """The chat doesn't exist, or belongs to someone else."""


class ChatService(BaseService):
    async def create_chat(self, title: str, user_id: UUID) -> ChatClass:
        new_chat = Chat(user_id=user_id, chat_title=title)
        self._session.add(new_chat)
        await self._session.commit()
        return ChatClass(id=new_chat.id, title=title, user_id=user_id)

    async def get_chat(self, user_id: UUID, chat_id: UUID) -> ChatClass:
        stmt = select(Chat).where(Chat.id == chat_id, Chat.user_id == user_id)
        chat = await self._session.scalar(stmt)
        if chat is None:
            raise ChatNotFound
        return ChatClass(id=chat.id, title=chat.chat_title, user_id=chat.user_id)

    async def add_message(self, chat_message: ChatMessageClass) -> None:
        self._session.add(
            ChatMessage(
                chat_id=chat_message.chat_id,
                producer=chat_message.producer,
                content=chat_message.content,
                sources=chat_message.sources,
            )
        )
        # Keeps the most recently used chat at the top of the list.
        await self._session.execute(
            update(Chat)
            .where(Chat.id == chat_message.chat_id)
            .values(updated_at=utcnow())
        )
        await self._session.commit()

    async def get_chat_list(self, user_id: UUID) -> list[ChatClass]:
        stmt = (
            select(Chat).where(Chat.user_id == user_id).order_by(Chat.updated_at.desc())
        )
        return [
            ChatClass(id=chat.id, title=chat.chat_title, user_id=chat.user_id)
            for chat in await self._session.scalars(stmt)
        ]

    async def get_chat_messages(
        self, user_id: UUID, chat_id: UUID
    ) -> list[ChatMessageClass]:
        await self.get_chat(user_id, chat_id)
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.chat_id == chat_id)
            .order_by(ChatMessage.created_at)
        )
        return [
            ChatMessageClass(
                chat_id=message.chat_id,
                producer=message.producer,
                content=message.content,
                sources=message.sources,
            )
            for message in await self._session.scalars(stmt)
        ]
