from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

from tools import search_web
from prompts import researcher_prompt, skill_gap_prompt
from resources import learning_resources

load_dotenv(dotenv_path="../.env")

mcp = FastMCP("job-market-mcp-server")


@mcp.tool()
async def web_search(query: str) -> str:
    """
    Exposed to both agents as an MCP tool.
    Calls Tavily search API and returns real-time web results
    formatted as readable text. Agents call this instead of
    importing Tavily directly — keeping tool logic centralised here.
    """
    return await search_web(query)


@mcp.prompt()
def get_researcher_prompt(role: str) -> str:
    """
    Fetched by research_agent at runtime.
    Returns a structured instruction telling the LLM to act as a
    job market expert and return salary, companies, skills,
    demand trend and hotspots as a strict JSON for the given role.
    """
    return researcher_prompt(role)


@mcp.prompt()
def get_skill_gap_prompt(market_data: str, user_skills: str) -> str:
    """
    Fetched by path_agent at runtime.
    Returns an instruction telling the LLM to compare the job market
    requirements against the user's current skills and produce a
    structured markdown report with gaps and a learning path.
    """
    return skill_gap_prompt(market_data, user_skills)


@mcp.resource("resources://learning-platforms")
def get_learning_resources() -> str:
    """
    Read by path_agent when generating the learning path section.
    Returns a curated list of platforms as JSON — names and URLs
    used by the LLM as text suggestions in the final report.
    Nothing is fetched from these URLs at runtime.
    """
    return learning_resources()


if __name__ == "__main__":
    mcp.run(transport="streamable-http")