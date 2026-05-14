import json
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.helpers import new_text_message
from agent import run_path_agent


class PathAgentExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        user_message = context.get_user_input()

        try:
            data = json.loads(user_message)
            market_data = data.get("market_data", "")
            user_skills = data.get("user_skills", "")
        except json.JSONDecodeError:
            market_data = user_message
            user_skills = ""

        result = await run_path_agent(market_data, user_skills)
        await event_queue.enqueue_event(new_text_message(result))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        pass