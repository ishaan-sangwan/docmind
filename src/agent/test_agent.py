from langchain_core.messages import HumanMessage
from langfuse import observe
from langfuse.langchain import CallbackHandler

from .agent import get_agent, langfuse

# Optional: verify credentials right away
langfuse.auth_check()


@observe()
async def main() -> None:
    query = input("query: ")
    langfuse_handler = CallbackHandler()

    agent = get_agent()

    async for message_chunk, _metadata in agent.astream(
        {"messages": [HumanMessage(content=query)]},
        config={"callbacks": [langfuse_handler]},
        stream_mode="messages",
    ):
        if message_chunk.content:
            print(message_chunk.content, end="", flush=True)
    print()


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
