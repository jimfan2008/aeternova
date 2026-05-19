import json
import logging
import re
import urllib.parse
import urllib.request

from agent_runtime.base_tool import BaseTool, ToolSchema, ToolParameter

_logger = logging.getLogger(__name__)


class WebSearchTool(BaseTool):
    schema = ToolSchema(
        name="web_search",
        description="Search the web for information. Returns a list of results with titles, snippets, and source URLs.",
        parameters=[
            ToolParameter(name="query", type="string", description="Search query"),
            ToolParameter(name="max_results", type="integer", description="Max results to return", required=False, default=5),
        ],
    )

    async def execute(self, query: str = "", max_results: int = 5) -> dict:
        try:
            results = _duckduckgo_search(query, max_results)
            return {"success": True, "results": results, "total": len(results), "query": query}
        except Exception as e:
            return {"success": False, "error": str(e), "results": []}


class WebExtractTool(BaseTool):
    schema = ToolSchema(
        name="web_extract",
        description="Extract the main text content from a web page URL. Returns page title, text content, and metadata.",
        parameters=[
            ToolParameter(name="url", type="string", description="Full URL of the page to extract"),
            ToolParameter(name="max_chars", type="integer", description="Max characters to return", required=False, default=10000),
        ],
    )

    async def execute(self, url: str = "", max_chars: int = 10000) -> dict:
        try:
            resp = _http_get_text(url, timeout=15)
            if resp is None:
                return {"success": False, "error": f"Failed to fetch {url}"}

            title = ""
            m = re.search(r'<title>(.*?)</title>', resp, re.IGNORECASE | re.DOTALL)
            if m:
                title = m.group(1).strip()

            text = _strip_html(resp)
            text = re.sub(r'\s+', ' ', text).strip()[:max_chars]

            return {
                "success": True,
                "url": url,
                "title": title,
                "text": text,
                "char_count": len(text),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}


def _duckduckgo_search(query: str, max_results: int = 5) -> list[dict]:
    results = []
    encoded = urllib.parse.quote(query)
    url = f"https://api.duckduckgo.com/?q={encoded}&format=json&no_html=1"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Aeternova/1.0"})
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read().decode())
        if data.get("AbstractText"):
            results.append({
                "title": data.get("Heading", ""),
                "snippet": data.get("AbstractText", ""),
                "source": data.get("AbstractSource", ""),
            })
        for topic in data.get("RelatedTopics", []):
            if "Text" in topic and len(results) < max_results:
                parts = topic["Text"].split(" - ", 1)
                results.append({"title": parts[0], "snippet": parts[1] if len(parts) > 1 else "", "source": topic.get("FirstURL", "")})
    except Exception:
        pass
    return results


def _http_get_text(url: str, timeout: int = 15) -> str | None:
    try:
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Aeternova/1.0"})
        resp = urllib.request.urlopen(req, timeout=timeout)
        return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return None


def _strip_html(html: str) -> str:
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<[^>]+>', ' ', html)
    html = re.sub(r'&nbsp;', ' ', html)
    html = re.sub(r'&amp;', '&', html)
    html = re.sub(r'&lt;', '<', html)
    html = re.sub(r'&gt;', '>', html)
    return html


WEB_TOOLS = {
    "web_search": WebSearchTool(),
    "web_extract": WebExtractTool(),
}
