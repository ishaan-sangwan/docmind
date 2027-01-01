from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Any, Literal, Protocol, Self

from deepagents import create_deep_agent
from langchain.agents import create_agent
from langchain.agents.middleware.types import InputAgentState
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool
from langfuse import Langfuse

from docmind.config.settings import settings

from .schema import AgentType
from .tools import get_relevant_documents

# CallbackHandler looks this client up, so it must exist before any handler does.
langfuse = Langfuse(
    public_key=settings.LANGFUSE_PUBLIC_KEY,
    secret_key=settings.LANGFUSE_SECRET_KEY,
    host=settings.LANGFUSE_HOST,
)


SYSTEM_PROMPT = """You are DocMind, a helpful RAG assistant.

Search results are numbered passages from the user's documents. Cite every claim you \
take from one by putting its number in square brackets right after the claim, like [1] \
or [2][3]. Only use numbers that appear in the search results for the current question, \
and cite only passages that support the claim. Don't write a list of sources: the app \
shows them. Say so when the documents don't answer the question."""


class ModelNotConfiguredError(Exception):
    """Raised when create() is called without a configured LLM."""


class AgentModeNotSupported(Exception):
    pass


class DocMindAgent(Protocol):
    def astream(
        self,
        input: InputAgentState,
        config: RunnableConfig | None = None,
        *,
        stream_mode: Literal["messages"] = "messages",
    ) -> AsyncIterator[Any]: ...


class DocMindAgentBuilder:
    def __init__(self) -> None:
        self._model: BaseChatModel | None = None
        self._tools: list[BaseTool] = []
        self._system_prompt: str | None = None
        self._agent_mode: AgentType = AgentType.REACT

    def with_model(self, llm: BaseChatModel) -> Self:
        self._model = llm
        return self

    def with_tools(self, tools: list[BaseTool]) -> Self:
        self._tools.extend(tools)
        return self

    def with_system_prompt(self, prompt: str) -> Self:
        self._system_prompt = prompt
        return self

    def set_agent_mode(self, agent_type: AgentType) -> Self:
        self._agent_mode = agent_type
        return self

    def create(self) -> DocMindAgent:
        if self._model is None:
            raise ModelNotConfiguredError("Call with_model() before create().")
        match self._agent_mode:
            case AgentType.REACT:
                return create_agent(
                    model=self._model,
                    tools=self._tools,
                    system_prompt=self._system_prompt,
                )
            case AgentType.DEEP:
                return create_deep_agent(
                    model=self._model,
                    tools=self._tools,
                    system_prompt=self._system_prompt,
                )
            case _:
                msg = f"agent mode {self._agent_mode} is not yet supported choose between react and deep"
                raise AgentModeNotSupported(msg)


def build_default_llm() -> ChatAnthropic:
    return ChatAnthropic(
        model_name="MiniMax-M4",
        api_key=settings.MINIMAX_API_KEY,
        base_url="https://api.minimax.io/anthropic",
        timeout=60,
        stop=None,
        max_tokens_to_sample=128_000,
    )


@lru_cache(maxsize=1)
def get_agent() -> DocMindAgent:
    """Build the agent once per process; it holds no per-request state."""
    return (
        DocMindAgentBuilder()
        .with_model(build_default_llm())
        .with_tools([get_relevant_documents])
        .with_system_prompt(SYSTEM_PROMPT)
        .set_agent_mode(AgentType.DEEP)
        .create()
    )
