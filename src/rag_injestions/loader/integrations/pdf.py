from pathlib import Path

import pymupdf4llm

from ...base import Loader
from ...schema import IngestionFile, Page
from ..registery import register
from ..schema import FileTypes


@register(FileTypes.PDF)
class PDFLoader(Loader):
    def load(self, file_path: Path, file_id: str) -> IngestionFile:
        pages = pymupdf4llm.to_markdown(file_path, page_chunks=True)
        return IngestionFile(
            pages=[
                Page(text=page["text"], number=page["metadata"]["page_number"])
                for page in pages
                if page["text"].strip()
            ],
            file_name=file_path.name,
            file_id=file_id,
        )
