from langchain_community.embeddings.minimax import MiniMaxEmbeddings

from docmind.config.settings import settings
from packages.logging import get_logger

from ...schema import Chunk
from ..base import Embedder
from ..registery import register
from ..schema import EmbedderType

logger = get_logger(__file__)


@register(EmbedderType.MINIMAX)
class MiniMaxEmbedder(Embedder):
    def __init__(self):
        self._model = MiniMaxEmbeddings(
            model="embo-01",
            api_key=settings.MINIMAX_API_KEY.get_secret_value(),
            group_id=settings.MINIMAX_GROUP_ID,
            endpoint_url="https://api.minimax.io/v1/embeddings",
        )
        logger.debug(settings)

    async def embedd(self, chunks: list[Chunk]):
        return await self._model.aembed_documents([i.page_content for i in chunks])
