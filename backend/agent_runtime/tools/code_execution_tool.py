import json
import logging
import os
import subprocess
import sys
import textwrap

from agent_runtime.base_tool import BaseTool, ToolSchema, ToolParameter
from agent_runtime import workspace

logger = logging.getLogger(__name__)


class ExecuteCodeTool(BaseTool):
    schema = ToolSchema(
        name="execute_code",
        description="Run a Python script in the agent's sandboxed workspace. The script has access to sandbox_read() and sandbox_write() for safe file I/O. Timeout and resource limits enforced.",
        parameters=[
            ToolParameter(name="code", type="string", description="Python code to execute"),
            ToolParameter(name="timeout", type="integer", description="Max execution time in seconds", required=False, default=60),
            ToolParameter(name="agent_id", type="string", description="Agent ID for workspace resolution", required=False, default=""),
        ],
    )

    async def execute(self, code: str = "", timeout: int = 60, agent_id: str = "") -> dict:
        aid = agent_id or os.environ.get("AETEROVA_AGENT_ID", "default")
        ws = workspace.get_workspace(aid)
        sb = workspace.init_sandbox(aid)
        script_dir = os.path.join(sb, "scripts")
        os.makedirs(script_dir, exist_ok=True)

        setup = workspace.SANDBOX_SETUP_CODE.format(workspace=ws, sandbox=sb, agent_id=aid)
        full_code = setup + "\n" + textwrap.dedent(code)

        script_path = os.path.join(script_dir, f"exec_{os.urandom(4).hex()}.py")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(full_code)

        try:
            result = subprocess.run(
                [sys.executable, script_path],
                capture_output=True, text=True, timeout=timeout,
                cwd=ws,
                env={
                    **os.environ,
                    "PYTHONIOENCODING": "utf-8",
                    "AETEROVA_AGENT_ID": aid,
                    "AETEROVA_WORKSPACE": ws,
                    "AETEROVA_SANDBOX": sb,
                    "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
                },
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout[:50000],
                "stderr": result.stderr[:10000],
                "exit_code": result.returncode,
                "workspace": ws,
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": f"Execution timed out after {timeout}s", "workspace": ws}
        except Exception as e:
            return {"success": False, "error": str(e), "workspace": ws}
        finally:
            if os.path.isfile(script_path):
                os.unlink(script_path)


class RunScriptTool(BaseTool):
    schema = ToolSchema(
        name="run_script",
        description="Run a shell command in the agent's sandboxed workspace. Working directory is the agent workspace.",
        parameters=[
            ToolParameter(name="command", type="string", description="Shell command to execute"),
            ToolParameter(name="timeout", type="integer", description="Max execution time in seconds", required=False, default=30),
            ToolParameter(name="agent_id", type="string", description="Agent ID for workspace resolution", required=False, default=""),
        ],
    )

    async def execute(self, command: str = "", timeout: int = 30, agent_id: str = "") -> dict:
        aid = agent_id or os.environ.get("AETEROVA_AGENT_ID", "default")
        ws = workspace.get_workspace(aid)
        sb = workspace.init_sandbox(aid)

        try:
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True, timeout=timeout,
                cwd=ws,
                env={
                    **os.environ,
                    "AETEROVA_AGENT_ID": aid,
                    "AETEROVA_WORKSPACE": ws,
                    "AETEROVA_SANDBOX": sb,
                },
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout[:50000],
                "stderr": result.stderr[:10000],
                "exit_code": result.returncode,
                "workspace": ws,
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": f"Command timed out after {timeout}s"}
        except Exception as e:
            return {"success": False, "error": str(e)}


CODEEXEC_TOOLS = {
    "execute_code": ExecuteCodeTool(),
    "run_script": RunScriptTool(),
}
