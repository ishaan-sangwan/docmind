import asyncio
import time
from functools import lru_cache
from uuid import uuid4

import numpy as np
import pytest

from docmind.config.settings import Settings
from docmind.db.data_models import DocumentChunk
from rag_injestions.embedder import get_embedder
from rag_injestions.embedder.factory import EmbedderNotSupported
from rag_injestions.embedder.integrations import huggingface
from rag_injestions.schema import Chunk

DIMENSIONS = DocumentChunk.__table__.c.embedding.type.dim


class FakeModel:
    def encode(self, texts: list[str], **_: object) -> np.ndarray:
        return np.array([[float(len(t))] * DIMENSIONS for t in texts])


@pytest.fixture(autouse=True)
def fake_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(huggingface, "_load_model", FakeModel)


def test_is_the_default_embedder() -> None:
    default = Settings.model_fields["EMBEDDER_TYPE"].default
    assert get_embedder(default) is huggingface.HuggingFaceEmbedder


async def test_embeds_every_chunk_in_order() -> None:
    file_id = uuid4()
    chunks = [Chunk("x" * n, {"file_id": file_id}) for n in range(1, 26)]

    embeddings = await huggingface.HuggingFaceEmbedder().embedd(chunks)

    assert [e.content for e in embeddings] == [c.page_content for c in chunks]
    assert [e.vector[0] for e in embeddings] == [float(n) for n in range(1, 26)]
    assert {e.file_id for e in embeddings} == {file_id}


async def test_embeds_query_as_a_single_vector() -> None:
    vector = await huggingface.HuggingFaceEmbedder().embedd_query("abc")
    assert vector == [3.0] * DIMENSIONS


async def test_simultaneous_searches_load_the_model_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loads = []

    @lru_cache(maxsize=1)
    def slow_load() -> FakeModel:
        loads.append(1)
        time.sleep(0.05)
        return FakeModel()

    monkeypatch.setattr(huggingface, "_load_model", slow_load)
    embedder = huggingface.HuggingFaceEmbedder()
    await asyncio.gather(*(embedder.embedd_query("abc") for _ in range(4)))

    assert len(loads) == 1


def test_unknown_embedder_names_the_type() -> None:
    with pytest.raises(EmbedderNotSupported, match="nope"):
        get_embedder("nope")
