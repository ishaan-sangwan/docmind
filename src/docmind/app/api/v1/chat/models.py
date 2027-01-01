from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints


class ChatRequest(BaseModel):
    query: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
    ]
    # The chat to continue. Without one, the question starts a new chat.
    chat_id: UUID | None = None
