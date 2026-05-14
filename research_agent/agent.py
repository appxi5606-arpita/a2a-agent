import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, SystemMessage
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from typing import TypedDict, Annotated
import operator

load_dotenv(dotenv_path="../.env")

MCP_SERVER_URL = "http://127.0.0.1:8000/mcp"


class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    role: str
    research_result: str


async def fetch_prompt_from_mcp(role: str) -> str:
    async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.get_prompt("get_researcher_prompt", {"role": role})
            return result.messages[0].content.text


async def search_via_mcp(query: str) -> str:
    async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("web_search", {"query": query})
            return result.content[0].text


async def research_node(state: AgentState) -> AgentState:
    role = state["role"]
    llm = ChatOpenAI(model="gpt-4o-mini", api_key=os.getenv("OPENAI_API_KEY"))

    prompt = await fetch_prompt_from_mcp(role)
    search_results = await search_via_mcp(f"{role} job market salary skills 2025")

    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content=f"Here is the latest search data:\n{search_results}\n\nNow return the structured JSON.")
    ]

    response = await llm.ainvoke(messages)
    return {"research_result": response.content}


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("research", research_node)
    graph.set_entry_point("research")
    graph.add_edge("research", END)
    return graph.compile()


async def run_research_agent(role: str) -> str:
    graph = build_graph()
    result = await graph.ainvoke({"role": role, "messages": [], "research_result": ""})
    return result["research_result"]