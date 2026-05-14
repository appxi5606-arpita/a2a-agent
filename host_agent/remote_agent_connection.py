from collections.abc import Callable

import httpx
from a2a.client import ClientFactory, ClientConfig
from a2a.types import (
    AgentCard,
    SendMessageRequest,
    SendMessageResponse,
    Task,
    TaskArtifactUpdateEvent,
    TaskStatusUpdateEvent,
)

TaskCallbackArg = Task | TaskStatusUpdateEvent | TaskArtifactUpdateEvent
TaskUpdateCallback = Callable[[TaskCallbackArg, AgentCard], Task]


class RemoteAgentConnections:
    """Holds the A2A client connection to a single remote agent."""

    def __init__(self, agent_card: AgentCard, agent_url: str):
        self._httpx_client = httpx.AsyncClient(timeout=60)
        config = ClientConfig(httpx_client=self._httpx_client)
        factory = ClientFactory(config=config)
        self.agent_client = factory.create(card=agent_card)
        self.card = agent_card

    def get_agent(self) -> AgentCard:
        return self.card

    async def send_message(self, message_request: SendMessageRequest) -> str:
        response = None
        async for item in self.agent_client.send_message(message_request):
            response = item

        if response is None:
            return "No response received"

        # Extract text from the response message parts
        try:
            if hasattr(response, 'message') and response.message:
                parts = response.message.parts
                return "".join(p.text for p in parts if p.text)
            elif hasattr(response, 'task') and response.task:
                task = response.task
                if task.artifacts:
                    texts = []
                    for artifact in task.artifacts:
                        for part in artifact.parts:
                            if part.text:
                                texts.append(part.text)
                    return "\n".join(texts)
        except Exception as e:
            print(f"Error extracting response: {e}")

        return str(response)