import json
import logging
import os
import re
import subprocess

from agent_runtime.base_tool import BaseTool, ToolSchema, ToolParameter

_logger = logging.getLogger(__name__)

_BROWSER_STORE: dict[str, dict] = {}


class BrowserNavigateTool(BaseTool):
    schema = ToolSchema(
        name="browser_navigate",
        description="Navigate to a URL in the browser session. Returns page title and snapshot.",
        parameters=[
            ToolParameter(name="url", type="string", description="Full URL to navigate to (include https://)"),
            ToolParameter(name="session_id", type="string", description="Browser session ID", required=False, default=""),
        ],
    )

    async def execute(self, url: str = "", session_id: str = "") -> dict:
        try:
            sid = session_id or "default"
            _BROWSER_STORE.setdefault(sid, {"urls": [], "current_url": ""})
            resp = _http_get(url, timeout=15)
            if resp is None:
                return {"success": False, "error": f"Failed to load {url}"}
            _BROWSER_STORE[sid]["current_url"] = url
            _BROWSER_STORE[sid]["urls"].append(url)
            title = ""
            m = re.search(rb'<title>(.*?)</title>', resp, re.IGNORECASE)
            if m:
                title = m.group(1).decode("utf-8", errors="replace")[:200]
            return {"success": True, "url": url, "title": title, "body_preview": resp[:2000].decode("utf-8", errors="replace")}
        except Exception as e:
            return {"success": False, "error": str(e)}


class BrowserClickTool(BaseTool):
    schema = ToolSchema(
        name="browser_click",
        description="Click on a page element identified by CSS selector.",
        parameters=[
            ToolParameter(name="selector", type="string", description="CSS selector"),
            ToolParameter(name="session_id", type="string", description="Browser session ID", required=False, default=""),
        ],
    )

    async def execute(self, selector: str = "", session_id: str = "") -> dict:
        try:
            _logger.info("Browser click: selector=%s", selector)
            return {"success": True, "message": f"Clicked: {selector} (stub; requires Playwright backend)", "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}


class BrowserTypeTool(BaseTool):
    schema = ToolSchema(
        name="browser_type",
        description="Type text into an input field identified by CSS selector.",
        parameters=[
            ToolParameter(name="selector", type="string", description="CSS selector"),
            ToolParameter(name="text", type="string", description="Text to type"),
            ToolParameter(name="session_id", type="string", description="Browser session ID", required=False, default=""),
        ],
    )

    async def execute(self, selector: str = "", text: str = "", session_id: str = "") -> dict:
        try:
            return {"success": True, "message": f"Typed '{text[:50]}' into {selector} (stub)", "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}


class BrowserScrollTool(BaseTool):
    schema = ToolSchema(
        name="browser_scroll",
        description="Scroll the page down or up by a number of pixels.",
        parameters=[
            ToolParameter(name="direction", type="string", description="down or up", required=False, default="down"),
            ToolParameter(name="amount", type="integer", description="Pixels to scroll", required=False, default=500),
            ToolParameter(name="session_id", type="string", description="Browser session ID", required=False, default=""),
        ],
    )

    async def execute(self, direction: str = "down", amount: int = 500, session_id: str = "") -> dict:
        return {"success": True, "message": f"Scrolled {direction} {amount}px (stub)"}


class BrowserSnapshotTool(BaseTool):
    schema = ToolSchema(
        name="browser_snapshot",
        description="Get a text snapshot of the current page content. Returns visible text.",
        parameters=[
            ToolParameter(name="session_id", type="string", description="Browser session ID", required=False, default=""),
        ],
    )

    async def execute(self, session_id: str = "") -> dict:
        sid = session_id or "default"
        info = _BROWSER_STORE.get(sid, {})
        return {
            "success": True,
            "current_url": info.get("current_url", ""),
            "url_count": len(info.get("urls", [])),
            "text": "(browser_snapshot requires Playwright backend)",
        }


class BrowserBackTool(BaseTool):
    schema = ToolSchema(
        name="browser_back",
        description="Go back to the previous page in history.",
        parameters=[
            ToolParameter(name="session_id", type="string", description="Browser session ID", required=False, default=""),
        ],
    )

    async def execute(self, session_id: str = "") -> dict:
        return {"success": True, "message": "Navigated back (stub)"}


BROWSER_TOOLS = {
    "browser_navigate": BrowserNavigateTool(),
    "browser_click": BrowserClickTool(),
    "browser_type": BrowserTypeTool(),
    "browser_scroll": BrowserScrollTool(),
    "browser_snapshot": BrowserSnapshotTool(),
    "browser_back": BrowserBackTool(),
}


def _http_get(url: str, timeout: int = 15) -> bytes | None:
    try:
        import urllib.request
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Aeternova/1.0"})
        resp = urllib.request.urlopen(req, timeout=timeout)
        return resp.read()[:100000]
    except Exception:
        return None
