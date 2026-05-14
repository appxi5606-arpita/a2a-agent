import uvicorn
from fastapi import FastAPI
from a2a.server.routes import create_jsonrpc_routes
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentSkill, AgentCapabilities, AgentInterface
from agent_executor import PathAgentExecutor
from dotenv import load_dotenv

load_dotenv(dotenv_path="../.env")

app = FastAPI(title="A2A Agent Server")


@app.get("/.well-known/agent-card.json")
def get_agent_card():
    return {
        "name": "Path Agent",
        "description": "Analyses skill gaps between a user's current skills and job market requirements. Generates a personalised learning path and career recommendations.",
        "url": "http://localhost:8002",
        "version": "1.0.0",
        "defaultInputModes": ["text"],
        "defaultOutputModes": ["text"],
        "capabilities": {"streaming": False},
        "supportedInterfaces": [
            {"url": "http://localhost:8002/", "protocolBinding": "JSONRPC"}
        ],
        "skills": [
            {
                "id": "skill_gap_analysis",
                "name": "Skill Gap Analysis",
                "description": "Takes job market research data and user's current skills, identifies gaps and returns a personalised learning path.",
                "tags": ["skills", "career", "learning", "gap-analysis"],
                "examples": [
                    "Analyse skill gaps for Data Scientist, I know Python and SQL",
                    "What skills am I missing for ML Engineer? I know Python and statistics",
                    "Create a learning path for Software Engineer role"
                ]
            }
        ],
        "authentication": {"schemes": ["public"]}
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


agent_card = AgentCard(
    name="Path Agent",
    description="Analyses skill gaps between a user's current skills and job market requirements. Generates a personalised learning path and career recommendations.",
    version="1.0.0",
    default_input_modes=["text"],
    default_output_modes=["text"],
    capabilities=AgentCapabilities(streaming=False),
    skills=[AgentSkill(
        id="skill_gap_analysis",
        name="Skill Gap Analysis",
        description="Takes job market research data and user's current skills, identifies gaps and returns a personalised learning path.",
        tags=["skills", "career", "learning", "gap-analysis"],
        examples=[
            "Analyse skill gaps for Data Scientist, I know Python and SQL",
            "What skills am I missing for ML Engineer? I know Python and statistics",
            "Create a learning path for Software Engineer role"
        ]
    )],
    supported_interfaces=[
        AgentInterface(url="http://localhost:8002/", protocol_binding="JSONRPC")
    ],
)

request_handler = DefaultRequestHandler(
    agent_executor=PathAgentExecutor(),
    task_store=InMemoryTaskStore(),
    agent_card=agent_card,
)

for route in create_jsonrpc_routes(request_handler, rpc_url="/"):
    app.router.routes.append(route)


if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8002)