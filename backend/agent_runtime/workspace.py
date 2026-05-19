import logging
import os
import shutil
import tempfile

logger = logging.getLogger(__name__)

WORKSPACE_BASE = os.environ.get("AETEROVA_WORKSPACE_BASE", "/workspaces")
SANDBOX_BASE = os.environ.get("AETEROVA_SANDBOX_BASE", "/sandboxes")


def _agent_path(agent_id: str) -> str:
    safe = agent_id.replace("/", "_").replace("..", "_")
    return os.path.join(WORKSPACE_BASE, safe)


def _sandbox_path(agent_id: str) -> str:
    safe = agent_id.replace("/", "_").replace("..", "_")
    return os.path.join(SANDBOX_BASE, safe)


def resolve_path(agent_id: str, given_path: str) -> str:
    ws = _agent_path(agent_id)
    if os.path.isabs(given_path):
        abspath = os.path.normpath(given_path)
    else:
        abspath = os.path.normpath(os.path.join(ws, given_path))
    if not abspath.startswith(os.path.normpath(ws) + os.sep) and abspath != os.path.normpath(ws):
        raise PermissionError(f"路径 {given_path} 不在 Agent 工作空间 {ws} 内")
    return abspath


def init_workspace(agent_id: str) -> str:
    ws = _agent_path(agent_id)
    os.makedirs(ws, exist_ok=True)
    for sub in ("files", "scripts", "tmp"):
        os.makedirs(os.path.join(ws, sub), exist_ok=True)
    logger.info("Workspace initialized: %s", ws)
    return ws


def init_sandbox(agent_id: str) -> str:
    sb = _sandbox_path(agent_id)
    if os.path.isdir(sb):
        shutil.rmtree(sb)
    os.makedirs(sb)
    for sub in ("files", "tmp"):
        os.makedirs(os.path.join(sb, sub), exist_ok=True)
    logger.info("Sandbox initialized: %s", sb)
    return sb


def clean_workspace(agent_id: str):
    ws = _agent_path(agent_id)
    sb = _sandbox_path(agent_id)
    for path in (ws, sb):
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
            logger.info("Removed: %s", path)


def get_workspace(agent_id: str) -> str:
    return _agent_path(agent_id)


def get_sandbox(agent_id: str) -> str:
    return _sandbox_path(agent_id)


def validate_in_workspace(agent_id: str, path: str) -> str:
    return resolve_path(agent_id, path)


SANDBOX_SETUP_CODE = """\
import os, sys, json, subprocess

WORKSPACE = {workspace!r}
SANDBOX = {sandbox!r}
AGENT_ID = {agent_id!r}

os.chdir(WORKSPACE)
os.environ['AETEROVA_AGENT_ID'] = AGENT_ID
os.environ['AETEROVA_WORKSPACE'] = WORKSPACE
os.environ['AETEROVA_SANDBOX'] = SANDBOX
sys.path.insert(0, WORKSPACE)
sys.path.insert(0, os.path.join(WORKSPACE, 'scripts'))

def sandbox_read(path):
    p = os.path.normpath(os.path.join(WORKSPACE, path)) if not os.path.isabs(path) else os.path.normpath(path)
    if not p.startswith(os.path.normpath(WORKSPACE) + os.sep) and p != os.path.normpath(WORKSPACE):
        return {{"error": "Permission denied: path outside workspace"}}
    with open(p, encoding='utf-8', errors='replace') as f:
        return {{"content": f.read()}}

def sandbox_write(path, content):
    p = os.path.normpath(os.path.join(WORKSPACE, path)) if not os.path.isabs(path) else os.path.normpath(path)
    if not p.startswith(os.path.normpath(WORKSPACE) + os.sep) and p != os.path.normpath(WORKSPACE):
        return {{"error": "Permission denied: path outside workspace"}}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(content)
    return {{"success": True}}
"""
