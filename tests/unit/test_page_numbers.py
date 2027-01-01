from pathlib import Path

import pymupdf

from rag_injestions.chunking_strategies.recursive import RecursiveChunking
from rag_injestions.loader import load


def chunk(path: Path) -> list[tuple[int | None, str]]:
    file = load(path, "file-1")
    metadata = {"file_id": file.file_id, "file_name": file.file_name}
    return [
        (c.metadata["page"], c.page_content)
        for c in RecursiveChunking().chunk(file.pages, metadata)
    ]


def test_pdf_chunks_know_their_page_and_blank_pages_are_skipped(tmp_path: Path) -> None:
    document = pymupdf.open()
    for text in ("The first page is about apples.", "", "The third is about pears."):
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)
    document.save(tmp_path / "a.pdf")

    chunks = chunk(tmp_path / "a.pdf")

    assert [page for page, _ in chunks] == [1, 3]
    assert "apples" in chunks[0][1]
    assert "pears" in chunks[1][1]


def test_a_long_page_gives_several_chunks_with_the_same_page(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("word " * 3000, encoding="utf-8")

    chunks = chunk(tmp_path / "a.md")

    assert len(chunks) > 1
    assert {page for page, _ in chunks} == {None}
