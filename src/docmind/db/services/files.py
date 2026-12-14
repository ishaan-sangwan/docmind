from typing import TYPE_CHECKING

from sqlalchemy import select

from docmind.utils.models.files import FileList

from ..data_models.files import File
from ._base import BaseService

if TYPE_CHECKING:
    from uuid import UUID


class FileNotFound(Exception):
    pass


class FilesService(BaseService):
    async def create_file(self, filename: str, user_id: UUID, key: str):
        new_file = File(name=filename, user_id=user_id, object_key=key)

        self._session.add(new_file)
        await self._session.commit()

    async def list_files(self) -> list[FileList]:
        query = select(File)
        result = await self._session.scalars(query)
        return [
            FileList(
                id=str(i.id),
                name=i.name,
                key=i.object_key,
                user_id=str(i.user_id),
            )
            for i in result
        ]

    async def get_file(self, id: str) -> FileList:
        query = select(File).where(File.id == id)
        result = (await self._session.scalars(query)).first()
        if result:
            return FileList(
                id=str(result.id),
                name=result.name,
                key=result.object_key,
                user_id=str(result.user_id),
            )
        else:
            raise FileNotFound
