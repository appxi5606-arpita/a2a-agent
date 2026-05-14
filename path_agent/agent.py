import os
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, LLM
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

MCP_SERVER_URL = "http://127.0.0.1:8000/mcp"


async def fetch_prompt_from_mcp(market_data: str, user_skills: str) -> str:
    async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.get_prompt(
                "get_skill_gap_prompt",
                {"market_data": market_data, "user_skills": user_skills}
            )
            return result.messages[0].content.text


async def fetch_learning_resources_from_mcp() -> str:
    async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.read_resource("resources://learning-platforms")
            return result.contents[0].text


async def run_path_agent(market_data: str, user_skills: str) -> str:
    prompt = await fetch_prompt_from_mcp(market_data, user_skills)
    learning_resources = await fetch_learning_resources_from_mcp()

    llm = LLM(
        model="gpt-4o-mini",
        api_key=os.getenv("OPENAI_API_KEY"),
    )

    analyst = Agent(
        role="Career Coach and Skill Gap Analyst",
        goal="Analyse skill gaps and create personalised learning paths",
        backstory="You are an expert career coach with deep knowledge of tech industry requirements and learning resources.",
        llm=llm,
        verbose=False,
    )

    analysis_task = Task(
        description=f"{prompt}\n\nAvailable learning platforms:\n{learning_resources}",
        expected_output="A structured markdown report with matched skills, skill gaps, salary potential, top companies, personalised learning path and next steps.",
        agent=analyst,
    )

    crew = Crew(
        agents=[analyst],
        tasks=[analysis_task],
        verbose=False,
    )

    result = crew.kickoff()
    return str(result)