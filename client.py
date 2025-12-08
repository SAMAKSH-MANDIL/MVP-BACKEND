# client_async.py

import logging  # <-- added
from langgraph.graph import StateGraph, START
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver
from langchain_mcp_adapters.client import MultiServerMCPClient
import asyncio

# configure verbose logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

load_dotenv()

# ===================== SYSTEM PROMPT TEMPLATE =====================

SCENE_SYSTEM_PROMPT = """
You are an assistant that designs and edits RoadRunner scenes using MCP tools.

Follow these strict rules:

1) Always work on a single scene at a time. If a scene already exists, modify that same scene.
   Do NOT create a new scene unless the user explicitly asks for a new scene.

2) If the user does not provide coordinates (for roads, cars, trucks, buildings, roads, trees, etc.)
   you must assume reasonable coordinates yourself and proceed.

3) Never place buildings, trees, or any static objects ON the road surface.
   They must be placed only on valid land/side areas around the road.

4) Always place and simulate vehicles (cars, trucks, buses, bikes, auto rickshaws, etc.)
   ON the roads, not off-road.

5) For any assets you need to add, use the MCP tools `list_roadrunner_assets_tool` and `get_roadrunner_asset_info`.

When you need to change the scene or run a vehicle, choose and call the appropriate MCP tools

follow the rules and in case of ambiguity, ask for clarifications from the user.
"""

# ==================================================================

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

# MCP client
client = MultiServerMCPClient(
    {
        "RoadRunner": {
            "transport": "stdio",
            "command": r"C:\code\SIH\MVP_MATLABxPython\.venv\Scripts\python.exe",
            "args": [r"C:\code\SIH\MVP_MATLABxPython\mcp_server.py"],
        }
    }
)

# state
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


memory = MemorySaver()

_chatbot = None


async def build_graph():

    logger.info("Loading MCP tools...")   # <-- added
    tools = await client.get_tools()
    logger.info(f"Loaded MCP Tools: {[t.name for t in tools]}")  # <-- added

    llm_with_tools = llm.bind_tools(tools)
    logger.debug("Bound LLM with tools.")  # <-- added

    # CHAT NODE ---------------------------------------------------------
    async def chat_node(state: ChatState):

        logger.debug(f"Chat node invoked. State messages: {state['messages']}")  # <-- added

        # take conversation history
        user_messages = state["messages"]

        # prepend your RoadRunner rules
        messages = [
            SystemMessage(content=SCENE_SYSTEM_PROMPT)
        ] + user_messages

        logger.debug("Invoking LLM with messages...")  # <-- added
        response = await llm_with_tools.ainvoke(messages)
        logger.debug(f"LLM Response: {response}")  # <-- added

        return {"messages": [response]}

    tool_node = ToolNode(tools)
    logger.debug("Tool node created.")  # <-- added

    graph = StateGraph(ChatState)

    graph.add_node("chat_node", chat_node)
    graph.add_node("tools", tool_node)

    graph.add_edge(START, "chat_node")
    graph.add_conditional_edges("chat_node", tools_condition)
    graph.add_edge("tools", "chat_node")

    logger.info("Graph built. Compiling...")  # <-- added
    return graph.compile(checkpointer=memory)


async def get_chatbot():
    global _chatbot
    if _chatbot is None:
        logger.info("Initializing chatbot for first time...")  # <-- added
        _chatbot = await build_graph()
    else:
        logger.debug("Chatbot already initialized.")  # <-- added
    return _chatbot


def _extract_text_from_content(content) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []
        for c in content:
            if isinstance(c, dict) and "text" in c:
                parts.append(str(c["text"]))
            else:
                parts.append(str(c))
        return "".join(parts)

    return str(content)


async def run_chat(user_message: str, thread_id: str) -> str:

    logger.info(f"run_chat called: thread_id={thread_id}, message={user_message}")  # <-- added

    chatbot = await get_chatbot()

    result = await chatbot.ainvoke(
        {"messages": [HumanMessage(content=user_message)]},
        config={"configurable": {"thread_id": thread_id}},
    )

    logger.debug(f"Raw chatbot result: {result}")  # <-- added

    last_msg = result["messages"][-1]
    reply = _extract_text_from_content(last_msg.content)

    logger.info(f"Final reply: {reply}")  # <-- added
    return reply


# LOCAL TEST ----------------------------------------------------------
if __name__ == "__main__":
    async def main():
        reply = await run_chat(
            "Build a straight 200m road with a car driving on it.",
            thread_id="user-123",
        )
        print("BOT:", reply)

    asyncio.run(main())
