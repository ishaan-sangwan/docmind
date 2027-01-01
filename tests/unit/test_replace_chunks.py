import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from docmind.db.services.chunks import ChunksService

FILE_ID = "7f0c1a52-4c0e-4f0a-9d57-0a4f6c1f9a11"


def test_replace_chunks_deletes_old_chunks_before_a_single_commit():
    calls = MagicMock()
    session = MagicMock(execute=AsyncMock(), commit=AsyncMock())
    for name in ("execute", "add_all", "commit"):
        calls.attach_mock(getattr(session, name), name)
    chunk = SimpleNamespace(file_id=FILE_ID, content="text", page=7, vector=[0.0] * 768)

    asyncio.run(ChunksService(session).replace_chunks(FILE_ID, [chunk]))

    assert [call[0] for call in calls.mock_calls] == ["execute", "add_all", "commit"]
    statement = str(session.execute.await_args.args[0])
    assert statement.startswith("DELETE FROM chunks WHERE chunks.file_id =")
    assert [(c.content, c.page) for c in session.add_all.call_args.args[0]] == [
        ("text", 7)
    ]
