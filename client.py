# client_async.py

from langgraph.graph import StateGraph, START
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver
from langchain_mcp_adapters.client import MultiServerMCPClient
import asyncio

load_dotenv()  # Load environment variables from .env file

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

# MCP client
client = MultiServerMCPClient(
    {
        "RoadRunner": {
            "transport": "stdio",
            "command": "C:\\code\\SIH\\MVP_MATLABxPython\\.venv\\Scripts\\python.exe",
            "args": ["C:\\code\\SIH\\MVP_MATLABxPython\\mcp_server.py"],
        }
    }
)


# state
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


memory = MemorySaver()

# Global cache taaki graph/scheduler ek hi baar bane
_chatbot = None


async def build_graph():
    """Async graph builder with MCP tools + Gemini."""

    # MCP se tools asynchronously laa rahe hain
    tools = await client.get_tools()
    print("Loaded tools from MCP:", [t.name for t in tools])

    llm_with_tools = llm.bind_tools(tools)

    # nodes
    async def chat_node(state: ChatState):
        messages = state["messages"]
        response = await llm_with_tools.ainvoke(messages)
        return {"messages": [response]}

    tool_node = ToolNode(tools)

    # defining graph and nodes
    graph = StateGraph(ChatState)

    graph.add_node("chat_node", chat_node)
    graph.add_node("tools", tool_node)

    # defining graph connections
    graph.add_edge(START, "chat_node")
    graph.add_conditional_edges("chat_node", tools_condition)
    graph.add_edge("tools", "chat_node")

    chatbot = graph.compile(checkpointer=memory)
    return chatbot


async def get_chatbot():
    """Ensure chatbot graph is built only once (lazy init)."""
    global _chatbot
    if _chatbot is None:
        _chatbot = await build_graph()
    return _chatbot


def _extract_text_from_content(content) -> str:
    # Agar already string hai, direct return
    if isinstance(content, str):
        return content

    # Gemini: list of parts: [{"type": "text", "text": "..."}]
    if isinstance(content, list):
        parts = []
        for c in content:
            if isinstance(c, dict):
                if c.get("type") == "text" and "text" in c:
                    parts.append(c["text"])
                else:
                    # agar kuch aur structure ho to bhi ignore mat karo
                    if "text" in c:
                        parts.append(str(c["text"]))
            else:
                parts.append(str(c))
        return "".join(parts)

    # fallback
    return str(content)


async def run_chat(user_message: str, thread_id: str) -> str:
    """
    Async version of your original run_chat.
    thread_id ke basis pe MemorySaver checkpointing karega.
    """

    chatbot = await get_chatbot()

    config = {"configurable": {"thread_id": thread_id}}

    result = await chatbot.ainvoke(
        {"messages": [HumanMessage(content=user_message)]},
        config=config,
    )

    last_message = result["messages"][-1]
    text_reply = _extract_text_from_content(last_message.content)
    return text_reply


# Example local test
if __name__ == "__main__":
    async def main():
        reply = await run_chat(
            "Give me all my expenses for the month of Nov from 1 Nov to 30 Nov",
            thread_id="user-123",
        )
        print("BOT:", reply)

    asyncio.run(main())
