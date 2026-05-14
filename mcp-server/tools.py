import os
from tavily import AsyncTavilyClient


async def search_web(query: str) -> str:
    client = AsyncTavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

    response = await client.search(
        query=query,
        search_depth="advanced",
        max_results=5,
        include_answer=True,
    )

    output = []

    if response.get("answer"):
        output.append(f"Summary: {response['answer']}\n")

    for result in response.get("results", []):
        output.append(f"- {result['title']}")
        output.append(f"  URL: {result['url']}")
        output.append(f"  {result['content'][:300]}\n")

    return "\n".join(output)