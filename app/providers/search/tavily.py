"""
app/providers/search/tavily.py
Tavily search provider — real-time web search for AI context.
"""
from typing import Optional
import httpx
from app.config import settings


async def search_web(
    query: str,
    max_results: int = 5,
    search_depth: str = "basic",
) -> dict:
    """
    Search the web using Tavily API.
    Returns structured results ready to inject into AI context.
    """
    if not settings.TAVILY_API_KEY:
        return {
            "query": query,
            "results": [],
            "error": "Search not configured",
        }

    payload = {
        "api_key": settings.TAVILY_API_KEY,
        "query": query,
        "search_depth": search_depth,
        "max_results": max_results,
        "include_answer": True,
        "include_raw_content": False,
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        results = []
        for item in data.get("results", []):
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "content": item.get("content", "")[:500],
            })

        return {
            "query": query,
            "answer": data.get("answer", ""),
            "results": results,
            "error": None,
        }

    except Exception as e:
        return {
            "query": query,
            "results": [],
            "error": str(e),
        }


def format_search_results_for_ai(search_data: dict) -> str:
    """
    Format search results as text to inject into AI system prompt.
    """
    if not search_data.get("results"):
        return ""

    lines = [
        f"Web search results for: {search_data['query']}",
        "---",
    ]

    if search_data.get("answer"):
        lines.append(f"Summary: {search_data['answer']}")
        lines.append("")

    for i, result in enumerate(search_data["results"], 1):
        lines.append(f"{i}. {result['title']}")
        lines.append(f"   URL: {result['url']}")
        lines.append(f"   {result['content']}")
        lines.append("")

    lines.append("---")
    lines.append("Use the above search results to answer the user's question accurately.")

    return "\n".join(lines)