import asyncio
import json
import os
import uuid

import httpx
from a2a.client import A2ACardResolver
from a2a.types import (
    AgentCard,
    Message,
    Part,
    Role,
    SendMessageRequest,
    SendMessageResponse,
    Task,
)
from dotenv import load_dotenv
from google.adk import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.tool_context import ToolContext
from remote_agent_connection import RemoteAgentConnections, TaskUpdateCallback

load_dotenv(dotenv_path="../.env")

RESEARCH_AGENT_URL = os.getenv("RESEARCH_AGENT_URL", "http://localhost:8001")
PATH_AGENT_URL = os.getenv("PATH_AGENT_URL", "http://localhost:8002")


class RoutingAgent:
    """Routes user queries to Research Agent or Path Agent via A2A protocol."""

    def __init__(self, task_callback: TaskUpdateCallback | None = None):
        self.task_callback = task_callback
        self.remote_agent_connections: dict[str, RemoteAgentConnections] = {}
        self.cards: dict[str, AgentCard] = {}
        self.agents: str = ""

    async def _async_init_components(self, remote_agent_addresses: list[str]) -> None:
        async with httpx.AsyncClient(timeout=30) as client:
            for address in remote_agent_addresses:
                card_resolver = A2ACardResolver(client, address)
                try:
                    card = await card_resolver.get_agent_card()
                    print(f"Card retrieved: {card.name}, interfaces: {card.supported_interfaces}")
                    remote_connection = RemoteAgentConnections(
                        agent_card=card, agent_url=address
                    )
                    self.remote_agent_connections[card.name] = remote_connection
                    self.cards[card.name] = card
                    print(f"Successfully connected to: {card.name}")
                except httpx.ConnectError as e:
                    print(f"ERROR: Failed to get agent card from {address}: {e}")
                except Exception as e:
                    print(f"ERROR: Failed to initialize connection for {address}: {e}")
                    import traceback
                    traceback.print_exc()

        agent_info = []
        for agent_detail_dict in self.list_remote_agents():
            agent_info.append(json.dumps(agent_detail_dict))
        self.agents = "\n".join(agent_info)

    @classmethod
    async def create(
        cls,
        remote_agent_addresses: list[str],
        task_callback: TaskUpdateCallback | None = None,
    ) -> "RoutingAgent":
        instance = cls(task_callback)
        await instance._async_init_components(remote_agent_addresses)
        return instance

    def create_agent(self) -> Agent:
        return Agent(
            model=LiteLlm(
                model="openai/gpt-4o-mini",
                api_key=os.getenv("OPENAI_API_KEY"),
            ),
            name="routing_agent",
            instruction=self.root_instruction,
            before_model_callback=self.before_model_callback,
            description="Orchestrates job market research and skill gap analysis by routing tasks to specialised agents.",
            tools=[self.send_message],
        )

    def root_instruction(self, context: ReadonlyContext) -> str:
        current_agent = self.check_active_agent(context)
        return f"""
You are an orchestrator for a Job Market Intelligence system.

Available agents:
{self.agents}

Rules:
- User asks to research a job role -> call "Research Agent"
- User asks for skill gap analysis -> first call "Research Agent", then pass result + user skills to "Path Agent"
- User provides text to analyse directly -> call "Path Agent"

Always delegate using send_message. Never answer from your own knowledge.
Currently active agent: {current_agent['active_agent']}
"""

    def check_active_agent(self, context: ReadonlyContext) -> dict:
        state = context.state
        if (
            "session_id" in state
            and "session_active" in state
            and state["session_active"]
            and "active_agent" in state
        ):
            return {"active_agent": f'{state["active_agent"]}'}
        return {"active_agent": "None"}

    def before_model_callback(self, callback_context: CallbackContext, llm_request):
        state = callback_context.state
        if "session_active" not in state or not state["session_active"]:
            if "session_id" not in state:
                state["session_id"] = str(uuid.uuid4())
            state["session_active"] = True

    def list_remote_agents(self):
        if not self.cards:
            return []
        remote_agent_info = []
        for card in self.cards.values():
            print(f"Found agent: {card.name}")
            print("=" * 100)
            remote_agent_info.append(
                {"name": card.name, "description": card.description}
            )
        return remote_agent_info

    async def send_message(self, agent_name: str, task: str, tool_context: ToolContext):
        """Send a task to a remote agent by name.

        Args:
            agent_name: Name of the agent - 'Research Agent' or 'Path Agent'.
            task: The task or data to send to the agent.
            tool_context: ADK tool context.
        """
        if agent_name not in self.remote_agent_connections:
            raise ValueError(f"Agent {agent_name} not found. Available: {list(self.remote_agent_connections.keys())}")

        state = tool_context.state
        state["active_agent"] = agent_name
        client = self.remote_agent_connections[agent_name]

        message_id = str(uuid.uuid4())
        context_id = state.get("context_id", str(uuid.uuid4()))

        message = Message(
            message_id=message_id,
            context_id=context_id,
            role=Role.ROLE_USER,
            parts=[Part(text=task)],
        )

        message_request = SendMessageRequest(message=message)
        print(message_request)

        send_response = await client.send_message(message_request)
        print("send_response", send_response)

        if not send_response:
            print("No response received. Aborting.")
            return None

        return send_response


def _get_initialized_routing_agent_sync() -> Agent:
    async def _async_main() -> Agent:
        routing_agent_instance = await RoutingAgent.create(
            remote_agent_addresses=[
                os.getenv("RESEARCH_AGENT_URL", "http://localhost:8001"),
                os.getenv("PATH_AGENT_URL", "http://localhost:8002"),
            ]
        )
        return routing_agent_instance.create_agent()

    try:
        return asyncio.run(_async_main())
    except RuntimeError as e:
        if "asyncio.run() cannot be called from a running event loop" in str(e):
            print(f"Warning: {e}")
        raise


root_agent = _get_initialized_routing_agent_sync()