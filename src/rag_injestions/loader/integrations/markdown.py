from pathlib import Path

from ...base import Loader
from ...schema import IngestionFile, Page
from ..registery import register
from ..schema import FileTypes


@register(FileTypes.MARKDOWN)
class MarkdownLoader(Loader):
    def load(self, file_path: Path, file_id: str) -> IngestionFile:
        with file_path.open("r") as file:
            return IngestionFile(
                pages=[Page(text=file.read(), number=None)],
                file_name=file_path.name,
                file_id=file_id,
            )
