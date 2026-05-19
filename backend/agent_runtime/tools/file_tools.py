import json
import logging
import os
from difflib import unified_diff

from agent_runtime.base_tool import BaseTool, ToolSchema, ToolParameter
from agent_runtime import workspace

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 10 * 1024 * 1024


class ReadFileTool(BaseTool):
    schema = ToolSchema(
        name="read_file",
        description="Read a text file from the agent workspace with line numbers. Path is relative to agent workspace.",
        parameters=[
            ToolParameter(name="path", type="string", description="File path (relative to workspace, or absolute within workspace)"),
            ToolParameter(name="offset", type="integer", description="Starting line number (1-indexed)", required=False, default=1),
            ToolParameter(name="limit", type="integer", description="Max lines to return", required=False, default=100),
            ToolParameter(name="agent_id", type="string", description="Agent ID for workspace resolution", required=False, default=""),
        ],
    )

    async def execute(self, path: str = "", offset: int = 1, limit: int = 100, agent_id: str = "") -> dict:
        try:
            aid = agent_id or os.environ.get("AETEROVA_AGENT_ID", "default")
            full = workspace.validate_in_workspace(aid, path)
            if not os.path.isfile(full):
                return {"success": False, "error": f"File not found: {path}", "workspace": workspace.get_workspace(aid)}
            size = os.path.getsize(full)
            if size > MAX_FILE_SIZE:
                return {"success": False, "error": f"File too large ({size} bytes)"}
            with open(full, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            if offset > len(lines):
                return {"success": False, "error": f"Offset {offset} exceeds file length {len(lines)}"}
            selected = lines[offset - 1 : offset - 1 + limit]
            content = "".join(f"{i+offset}|{line}" for i, line in enumerate(selected))
            return {
                "success": True, "content": content, "total_lines": len(lines),
                "path": path, "offset": offset, "returned": len(selected),
                "workspace": workspace.get_workspace(aid),
            }
        except PermissionError as e:
            return {"success": False, "error": str(e)}
        except Exception as e:
            return {"success": False, "error": str(e)}


class WriteFileTool(BaseTool):
    schema = ToolSchema(
        name="write_file",
        description="Write content to a file in the agent workspace. Creates parent directories automatically. Path is relative to agent workspace.",
        parameters=[
            ToolParameter(name="path", type="string", description="File path (relative to workspace, or absolute within workspace)"),
            ToolParameter(name="content", type="string", description="Content to write"),
            ToolParameter(name="agent_id", type="string", description="Agent ID for workspace resolution", required=False, default=""),
        ],
    )

    async def execute(self, path: str = "", content: str = "", agent_id: str = "") -> dict:
        try:
            aid = agent_id or os.environ.get("AETEROVA_AGENT_ID", "default")
            full = workspace.validate_in_workspace(aid, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(content)
            return {"success": True, "path": path, "size": len(content), "workspace": workspace.get_workspace(aid)}
        except PermissionError as e:
            return {"success": False, "error": str(e)}
        except Exception as e:
            return {"success": False, "error": str(e)}


class SearchFilesTool(BaseTool):
    schema = ToolSchema(
        name="search_files",
        description="Search file contents or find files by name within the agent workspace.",
        parameters=[
            ToolParameter(name="pattern", type="string", description="Search pattern (regex supported)"),
            ToolParameter(name="file_glob", type="string", description="File glob pattern (e.g. *.py)", required=False, default=""),
            ToolParameter(name="max_results", type="integer", description="Max results", required=False, default=20),
            ToolParameter(name="agent_id", type="string", description="Agent ID for workspace resolution", required=False, default=""),
        ],
    )

    async def execute(self, pattern: str = "", file_glob: str = "", max_results: int = 20, agent_id: str = "") -> dict:
        try:
            aid = agent_id or os.environ.get("AETEROVA_AGENT_ID", "default")
            ws = workspace.get_workspace(aid)
            results = []
            for root, dirs, files in os.walk(ws):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d != "node_modules"]
                for fname in files:
                    if file_glob and not fname.endswith(file_glob.replace("*", "")):
                        continue
                    fpath = os.path.join(root, fname)
                    rel = os.path.relpath(fpath, ws)
                    try:
                        with open(fpath, encoding="utf-8", errors="replace") as f:
                            for i, line in enumerate(f, 1):
                                if pattern in line:
                                    results.append({"file": rel, "line": i, "content": line.rstrip()[:200]})
                                    if len(results) >= max_results:
                                        return {"success": True, "results": results, "total": len(results), "workspace": ws}
                    except Exception:
                        continue
            return {"success": True, "results": results, "total": len(results), "workspace": ws}
        except Exception as e:
            return {"success": False, "error": str(e)}


class PatchFileTool(BaseTool):
    schema = ToolSchema(
        name="patch",
        description="Apply a targeted find-and-replace edit to a file in the agent workspace. Returns unified diff.",
        parameters=[
            ToolParameter(name="path", type="string", description="File path (relative to workspace, or absolute within workspace)"),
            ToolParameter(name="old_string", type="string", description="Text to find (must match exactly)"),
            ToolParameter(name="new_string", type="string", description="Replacement text"),
            ToolParameter(name="agent_id", type="string", description="Agent ID for workspace resolution", required=False, default=""),
        ],
    )

    async def execute(self, path: str = "", old_string: str = "", new_string: str = "", agent_id: str = "") -> dict:
        try:
            aid = agent_id or os.environ.get("AETEROVA_AGENT_ID", "default")
            full = workspace.validate_in_workspace(aid, path)
            if not os.path.isfile(full):
                return {"success": False, "error": f"File not found: {path}"}
            with open(full, encoding="utf-8") as f:
                content = f.read()
            if old_string not in content:
                return {"success": False, "error": "old_string not found in file"}
            new_content = content.replace(old_string, new_string, 1)
            diff = list(unified_diff(content.splitlines(True), new_content.splitlines(True), fromfile="a", tofile="b"))
            with open(full, "w", encoding="utf-8") as f:
                f.write(new_content)
            return {"success": True, "diff": "".join(diff), "path": path, "workspace": workspace.get_workspace(aid)}
        except PermissionError as e:
            return {"success": False, "error": str(e)}
        except Exception as e:
            return {"success": False, "error": str(e)}


FILE_TOOLS = {
    "read_file": ReadFileTool(),
    "write_file": WriteFileTool(),
    "search_files": SearchFilesTool(),
    "patch": PatchFileTool(),
}
