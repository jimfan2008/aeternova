import json
import logging
import os
import socket
import time
import uuid

from agent_runtime.base_tool import BaseTool, ToolSchema, ToolParameter

_logger = logging.getLogger(__name__)

_CRON_STORE: dict[str, dict] = {}


class CronJobTool(BaseTool):
    schema = ToolSchema(
        name="cronjob",
        description="Unified scheduled-task manager. Supports create, list, update, pause, resume, run, and remove actions. Runs tasks in isolated sessions.",
        parameters=[
            ToolParameter(name="action", type="string", description="Action: create, list, update, pause, resume, run, remove"),
            ToolParameter(name="name", type="string", description="Job name (required for create/update/remove)", required=False, default=""),
            ToolParameter(name="schedule", type="string", description="Cron expression or natural language (required for create)", required=False, default=""),
            ToolParameter(name="prompt", type="string", description="Task description or script to run (required for create)", required=False, default=""),
            ToolParameter(name="enabled_toolsets", type="string", description="Comma-separated toolset names for this job", required=False, default=""),
        ],
    )

    async def execute(self, action: str = "", **kwargs) -> dict:
        handlers = {
            "create": self._create,
            "list": self._list,
            "update": self._update,
            "pause": self._pause,
            "resume": self._resume,
            "run": self._run,
            "remove": self._remove,
        }
        handler = handlers.get(action)
        if not handler:
            return {"success": False, "error": f"Unknown action: {action}. Valid: {', '.join(handlers.keys())}"}
        return await handler(**kwargs)

    async def _create(self, name: str = "", schedule: str = "", prompt: str = "", enabled_toolsets: str = "", **kwargs) -> dict:
        if not name:
            return {"success": False, "error": "name is required"}
        if not schedule:
            return {"success": False, "error": "schedule is required"}
        if not prompt:
            return {"success": False, "error": "prompt is required"}
        if name in _CRON_STORE:
            return {"success": False, "error": f"Job '{name}' already exists"}

        cron_expr = self._parse_schedule(schedule)
        job = {
            "id": str(uuid.uuid4())[:8],
            "name": name,
            "schedule": schedule,
            "cron_expression": cron_expr,
            "prompt": prompt,
            "enabled_toolsets": [t.strip() for t in enabled_toolsets.split(",") if t.strip()] if enabled_toolsets else [],
            "status": "active",
            "created_at": time.time(),
            "last_run": None,
            "run_count": 0,
        }
        _CRON_STORE[name] = job
        return {"success": True, "job": job, "message": f"Cron job '{name}' created ({cron_expr})"}

    async def _list(self, **kwargs) -> dict:
        jobs = list(_CRON_STORE.values())
        return {"success": True, "jobs": jobs, "total": len(jobs)}

    async def _update(self, name: str = "", schedule: str = "", prompt: str = "", enabled_toolsets: str = "", **kwargs) -> dict:
        if name not in _CRON_STORE:
            return {"success": False, "error": f"Job '{name}' not found"}
        job = _CRON_STORE[name]
        if schedule:
            job["schedule"] = schedule
            job["cron_expression"] = self._parse_schedule(schedule)
        if prompt:
            job["prompt"] = prompt
        if enabled_toolsets:
            job["enabled_toolsets"] = [t.strip() for t in enabled_toolsets.split(",") if t.strip()]
        return {"success": True, "job": job}

    async def _pause(self, name: str = "", **kwargs) -> dict:
        if name not in _CRON_STORE:
            return {"success": False, "error": f"Job '{name}' not found"}
        _CRON_STORE[name]["status"] = "paused"
        return {"success": True, "message": f"Job '{name}' paused"}

    async def _resume(self, name: str = "", **kwargs) -> dict:
        if name not in _CRON_STORE:
            return {"success": False, "error": f"Job '{name}' not found"}
        _CRON_STORE[name]["status"] = "active"
        return {"success": True, "message": f"Job '{name}' resumed"}

    async def _run(self, name: str = "", **kwargs) -> dict:
        if name not in _CRON_STORE:
            return {"success": False, "error": f"Job '{name}' not found"}
        job = _CRON_STORE[name]
        job["last_run"] = time.time()
        job["run_count"] += 1
        return {"success": True, "message": f"Job '{name}' triggered", "prompt": job["prompt"]}

    async def _remove(self, name: str = "", **kwargs) -> dict:
        if name not in _CRON_STORE:
            return {"success": False, "error": f"Job '{name}' not found"}
        del _CRON_STORE[name]
        return {"success": True, "message": f"Job '{name}' removed"}

    def _parse_schedule(self, schedule: str) -> str:
        mapping = {
            "every minute": "* * * * *",
            "every hour": "0 * * * *",
            "every day": "0 0 * * *",
            "daily": "0 0 * * *",
            "every week": "0 0 * * 0",
            "weekly": "0 0 * * 0",
            "every month": "0 0 1 * *",
            "monthly": "0 0 1 * *",
            "every 5 minutes": "*/5 * * * *",
            "every 15 minutes": "*/15 * * * *",
            "every 30 minutes": "*/30 * * * *",
        }
        key = schedule.strip().lower()
        if key in mapping:
            return mapping[key]
        if len(schedule.split()) == 5:
            return schedule
        return "0 0 * * *"


CRON_TOOLS = {"cronjob": CronJobTool()}
