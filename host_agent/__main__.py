import asyncio
import traceback
from collections.abc import AsyncIterator
from pprint import pformat

import gradio as gr
from google.adk.events import Event
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from routing_agent import root_agent

APP_NAME = "job_market_intelligence"
USER_ID = "default_user"
SESSION_ID = "default_session"
SESSION_SERVICE = InMemorySessionService()


def create_runner():
    return Runner(agent=root_agent, app_name=APP_NAME, session_service=SESSION_SERVICE)


ROUTING_AGENT_RUNNER = create_runner()


def user_msg(text):
    return {"role": "user", "content": text}


def assistant_msg(text):
    return {"role": "assistant", "content": text}


async def chat(message: str, history: list) -> AsyncIterator[list]:
    global ROUTING_AGENT_RUNNER
    if history is None:
        history = []

    try:
        event_iterator: AsyncIterator[Event] = ROUTING_AGENT_RUNNER.run_async(
            user_id=USER_ID,
            session_id=SESSION_ID,
            new_message=types.Content(role="user", parts=[types.Part(text=message)]),
        )

        async for event in event_iterator:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.function_call:
                        formatted = f"```python\n{pformat(part.function_call.model_dump(exclude_none=True), indent=2)}\n```"
                        yield history + [user_msg(message), assistant_msg(f"Routing to: `{part.function_call.name}`\n{formatted}")]
                    elif part.function_response:
                        resp = part.function_response.response
                        data = resp.get("response") if isinstance(resp, dict) and "response" in resp else resp
                        formatted = f"```json\n{pformat(data, indent=2)}\n```"
                        yield history + [user_msg(message), assistant_msg(f"Response from: `{part.function_response.name}`\n{formatted}")]

            if event.is_final_response():
                text = ""
                if event.content and event.content.parts:
                    text = "".join(p.text for p in event.content.parts if p.text)
                elif event.actions and event.actions.escalate:
                    text = f"Agent escalated: {event.error_message or 'No message'}"

                if text.strip():
                    with open("../output/report.md", "w", encoding="utf-8") as f:
                        f.write(text)
                    yield history + [user_msg(message), assistant_msg(text)]
                return

    except Exception as e:
        print("Error:", e)
        traceback.print_exc()
        yield history + [user_msg(message), assistant_msg(f"Error: {str(e)}")]


async def clear_chat():
    global ROUTING_AGENT_RUNNER
    try:
        await SESSION_SERVICE.delete_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID)
        await SESSION_SERVICE.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID)
        ROUTING_AGENT_RUNNER = create_runner()
    except Exception as e:
        print("Clear error:", e)
    return []


CSS = """
* { box-sizing: border-box; }

body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    background: #f0f4f8;
}

.header {
    background: #1a2332;
    color: white;
    padding: 24px 32px;
    border-radius: 12px;
    margin-bottom: 20px;
}

.header h1 {
    font-size: 1.6rem;
    font-weight: 600;
    margin: 0 0 6px 0;
    color: white;
    letter-spacing: -0.02em;
}

.header p {
    color: #8fa3b8;
    margin: 0;
    font-size: 0.85rem;
}

.sidebar {
    background: white;
    border-radius: 12px;
    padding: 20px;
    border: 1px solid #e2e8f0;
}

.sidebar-section-title {
    font-size: 0.7rem;
    font-weight: 600;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 0 0 10px 0;
}

.example-query {
    background: #f8fafc;
    border: 1px solid #e8edf2;
    border-radius: 8px;
    padding: 9px 12px;
    margin-bottom: 7px;
    font-size: 0.8rem;
    color: #334155;
    line-height: 1.4;
}

.agent-row {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
    font-size: 0.8rem;
    color: #475569;
}

.agent-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}

.divider {
    border: none;
    border-top: 1px solid #f1f5f9;
    margin: 16px 0;
}

.stack-item {
    font-size: 0.78rem;
    color: #64748b;
    padding: 3px 0;
}

.footer {
    text-align: center;
    color: #94a3b8;
    font-size: 0.75rem;
    padding-top: 4px;
}
"""


def main():
    asyncio.run(SESSION_SERVICE.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID))

    with gr.Blocks(title="Job Market Intelligence", css=CSS) as demo:

        gr.HTML("""
        <div class="header">
            <h1>Job Market Intelligence System</h1>
            <p>A2A Protocol &nbsp;&middot;&nbsp; Research Agent (LangGraph) &nbsp;&middot;&nbsp; Path Agent (CrewAI) &nbsp;&middot;&nbsp; MCP Server &nbsp;&middot;&nbsp; Google ADK Orchestrator</p>
        </div>
        """)

        with gr.Row(equal_height=False):

            with gr.Column(scale=1, min_width=220):
                gr.HTML("""
                <div class="sidebar">
                    <p class="sidebar-section-title">Example Queries</p>

                    <div class="example-query">Research the job market for Data Scientist in India</div>
                    <div class="example-query">Analyse skill gaps for ML Engineer, my skills are Python and SQL</div>
                    <div class="example-query">What skills am I missing for Software Engineer, I know Java</div>
                    <div class="example-query">Research and analyse Data Analyst role, my skills are Excel and SQL</div>

                    <hr class="divider">

                    <p class="sidebar-section-title">Active Agents</p>

                    <div class="agent-row">
                        <div class="agent-dot" style="background:#22c55e;"></div>
                        Research Agent &nbsp;<span style="color:#94a3b8;">:8001</span>
                    </div>
                    <div class="agent-row">
                        <div class="agent-dot" style="background:#3b82f6;"></div>
                        Path Agent &nbsp;<span style="color:#94a3b8;">:8002</span>
                    </div>
                    <div class="agent-row">
                        <div class="agent-dot" style="background:#a855f7;"></div>
                        MCP Server &nbsp;<span style="color:#94a3b8;">:8000</span>
                    </div>

                    <hr class="divider">

                    <p class="sidebar-section-title">Technology Stack</p>
                    <div class="stack-item">Google A2A Protocol</div>
                    <div class="stack-item">LangGraph + CrewAI</div>
                    <div class="stack-item">FastMCP Server</div>
                    <div class="stack-item">Tavily Search API</div>
                    <div class="stack-item">GPT-4o-mini</div>
                    <div class="stack-item">Google ADK</div>
                </div>
                """)

            with gr.Column(scale=3):
                chatbot = gr.Chatbot(
                    height=520,
                    show_label=False,
                    placeholder="<div style='text-align:center; color:#94a3b8; padding-top:100px;'><p style='font-size:1rem; font-weight:500;'>Job Market Intelligence</p><p style='font-size:0.85rem;'>Ask about job markets or request a skill gap analysis</p></div>",
                )

                with gr.Row():
                    msg = gr.Textbox(
                        placeholder="Enter your query here...",
                        show_label=False,
                        scale=5,
                        container=False,
                        lines=1,
                    )
                    send_btn = gr.Button("Send", variant="primary", scale=1, min_width=80)

                with gr.Row():
                    clear_btn = gr.Button("Clear Chat", variant="secondary", scale=1)
                    gr.HTML('<div class="footer">Report is saved to output/report.md after each response</div>')

        msg.submit(fn=chat, inputs=[msg, chatbot], outputs=chatbot, queue=True).then(lambda: "", outputs=msg)
        send_btn.click(fn=chat, inputs=[msg, chatbot], outputs=chatbot, queue=True).then(lambda: "", outputs=msg)
        clear_btn.click(fn=clear_chat, outputs=chatbot, queue=False).then(lambda: "", outputs=msg)

    print("Launching on http://127.0.0.1:7860 ...")
    demo.queue(max_size=50).launch(server_name="0.0.0.0", server_port=7860, share=False)


if __name__ == "__main__":
    main()