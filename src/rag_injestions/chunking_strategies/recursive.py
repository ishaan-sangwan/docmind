from langchain_text_splitters import RecursiveCharacterTextSplitter

from ..base import ChunkingStrategy
from ..schema import Chunk, ChunkMetadata, Page


class RecursiveChunking(ChunkingStrategy):
    def chunk(self, pages: list[Page], metadata: ChunkMetadata) -> list[Chunk]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=4_000,
            chunk_overlap=200,  # overlapping characters between adjacent chunks
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )
        # Pages are split separately, so that every chunk belongs to exactly one.
        documents = splitter.create_documents(
            texts=[page.text for page in pages],
            metadatas=[{**metadata, "page": page.number} for page in pages],
        )

        return [
            Chunk(
                i.page_content,
                ChunkMetadata(
                    file_id=i.metadata["file_id"],
                    file_name=i.metadata["file_name"],
                    page=i.metadata["page"],
                ),
            )
            for i in documents
        ]
