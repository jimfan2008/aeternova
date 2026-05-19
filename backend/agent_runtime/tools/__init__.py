from agent_runtime.tools.file_tools import FILE_TOOLS
from agent_runtime.tools.code_execution_tool import CODEEXEC_TOOLS
from agent_runtime.tools.cron_tool import CRON_TOOLS
from agent_runtime.tools.browser_tool import BROWSER_TOOLS
from agent_runtime.tools.web_tools import WEB_TOOLS


ALL_TOOLS: dict[str, object] = {}
ALL_TOOLS.update(FILE_TOOLS)
ALL_TOOLS.update(CODEEXEC_TOOLS)
ALL_TOOLS.update(CRON_TOOLS)
ALL_TOOLS.update(BROWSER_TOOLS)
ALL_TOOLS.update(WEB_TOOLS)

TOOLSETS: dict[str, dict] = {
    "file": {"description": "File reading, writing, searching, and editing", "tools": list(FILE_TOOLS.keys())},
    "code_execution": {"description": "Run Python scripts and shell commands", "tools": list(CODEEXEC_TOOLS.keys())},
    "cronjob": {"description": "Schedule and manage recurring tasks", "tools": list(CRON_TOOLS.keys())},
    "browser": {"description": "Browser automation for web interaction", "tools": list(BROWSER_TOOLS.keys())},
    "web": {"description": "Web search and page content extraction", "tools": list(WEB_TOOLS.keys())},
}

COMPOSITE_TOOLSETS: dict[str, dict] = {
    "debugging": {"description": "Debug bundle — file + code + web", "includes": ["file", "code_execution", "web"]},
    "default": {"description": "Default toolset — file + web", "includes": ["file", "web"]},
    "full": {"description": "All tools", "includes": list(TOOLSETS.keys())},
    "safe": {"description": "Read-only: web search and extract only", "includes": ["web"]},
}


def install_tools(registry):
    for name, tool in ALL_TOOLS.items():
        registry.register(tool)


def get_toolset_names() -> list[str]:
    return list(TOOLSETS.keys()) + list(COMPOSITE_TOOLSETS.keys())


def resolve_toolset(name: str) -> list[str]:
    if name in COMPOSITE_TOOLSETS:
        tools = []
        for incl in COMPOSITE_TOOLSETS[name].get("includes", []):
            tools.extend(resolve_toolset(incl))
        return tools
    ts = TOOLSETS.get(name)
    if ts:
        return ts.get("tools", [])
    return []
