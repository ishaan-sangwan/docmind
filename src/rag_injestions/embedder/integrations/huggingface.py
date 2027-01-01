import asyncio
import threading
from functools import lru_cache
from typing import TYPE_CHECKING, Any

from packages.logging import get_logger

from ...schema import Chunk
from ..base import Embedder
from ..registery import register
from ..schema import EmbedderType, Embedding

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

logger = get_logger(__file__)

# 768 dimensions, matching the pgvector column. The 8192-token context matters too:
# chunks are up to 15,000 characters, and 512-token models would truncate them.
MODEL_NAME = "Alibaba-NLP/gte-modernbert-base"

# Kept small so full-length chunks fit on a 4 GB GPU.
BATCH_SIZE = 2

# Searches run in threads. Without this, those that arrive before the model is loaded
# would each load a copy, and together they would run the GPU out of memory.
_model_lock = threading.Lock()


@lru_cache(maxsize=1)
def _load_model() -> SentenceTransformer:
    """Load the model once per process; the worker builds an embedder per task."""
    # Imported here because every integration is imported at startup, and torch is slow.
    import torch
    from sentence_transformers import SentenceTransformer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu":
        logger.warning("CUDA is not available, embedding on the CPU")
    logger.info(f"Loading {MODEL_NAME} on {device}")
    # The checkpoint defaults to float16, which is unreliable on GTX 16-series GPUs.
    model_kwargs: dict[str, Any] = {"dtype": torch.float32}
    try:
        # Skips the Hub's update check, which can hang on a bad network.
        return SentenceTransformer(
            MODEL_NAME, local_files_only=True, device=device, model_kwargs=model_kwargs
        )
    except OSError:
        logger.info(f"{MODEL_NAME} is not cached, downloading it")
        return SentenceTransformer(MODEL_NAME, device=device, model_kwargs=model_kwargs)


def _encode(texts: list[str]) -> list[list[float]]:
    with _model_lock:
        vectors = _load_model().encode(
            texts,
            batch_size=BATCH_SIZE,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
    result: list[list[float]] = vectors.tolist()
    return result


@register(EmbedderType.HUGGINGFACE)
class HuggingFaceEmbedder(Embedder):
    async def embedd(self, chunks: list[Chunk]) -> list[Embedding]:
        # Run in a thread so the event loop keeps serving queue heartbeats.
        vectors = await asyncio.to_thread(_encode, [c.page_content for c in chunks])
        return [
            Embedding(
                vector=vector,
                file_id=chunk.metadata["file_id"],
                content=chunk.page_content,
                page=chunk.metadata.get("page"),
            )
            for vector, chunk in zip(vectors, chunks, strict=True)
        ]

    async def embedd_query(self, query: str) -> list[float]:
        vectors = await asyncio.to_thread(_encode, [query])
        return vectors[0]
