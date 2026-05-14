import uvicorn
from fastapi import FastAPI
from a2a.server.routes import create_jsonrpc_routes
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentSkill, AgentCapabilities, AgentInterface
from agent_executor import ResearchAgentExecutor
from dotenv import load_dotenv

load_dotenv(dotenv_path="../.env")

app = FastAPI(title="A2A Agent Server")


@app.get("/.well-known/agent-card.json")
def get_agent_card():
    return {
        "name": "Research Agent",
        "description": "Researches the current job market for a given role. Returns salary ranges, top hiring companies, required skills, demand trends and hotspots.",
        "url": "http://localhost:8001",
        "version": "1.0.0",
        "defaultInputModes": ["text"],
        "defaultOutputModes": ["text"],
        "capabilities": {"streaming": False},
        "supportedInterfaces": [
            {"url": "http://localhost:8001/", "protocolBinding": "JSONRPC"}
        ],
        "skills": [
            {
                "id": "job_market_research",
                "name": "Job Market Research",
                "description": "Takes a job role as input and returns structured job market data including salaries, companies, skills and trends.",
                "tags": ["research", "jobs", "market", "careers"],
                "examples": [
                    "Research the job market for Data Scientist",
                    "What is the market like for ML Engineers?",
                    "Research Software Engineer job market"
                ]
            }
        ],
        "authentication": {"schemes": ["public"]}
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


agent_card = AgentCard(
    name="Research Agent",
    description="Researches the current job market for a given role. Returns salary ranges, top hiring companies, required skills, demand trends and hotspots.",
    version="1.0.0",
    default_input_modes=["text"],
    default_output_modes=["text"],
    capabilities=AgentCapabilities(streaming=False),
    skills=[AgentSkill(
        id="job_market_research",
        name="Job Market Research",
        description="Takes a job role as input and returns structured job market data including salaries, companies, skills and trends.",
        tags=["research", "jobs", "market", "careers"],
        examples=[
            "Research the job market for Data Scientist",
            "What is the market like for ML Engineers?",
            "Research Software Engineer job market"
        ]
    )],
    supported_interfaces=[
        AgentInterface(url="http://localhost:8001/", protocol_binding="JSONRPC")
    ],
)

request_handler = DefaultRequestHandler(
    agent_executor=ResearchAgentExecutor(),
    task_store=InMemoryTaskStore(),
    agent_card=agent_card,
)

for route in create_jsonrpc_routes(request_handler, rpc_url="/"):
    app.router.routes.append(route)


if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8001)