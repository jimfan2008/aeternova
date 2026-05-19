import json
import logging
import os
import shutil
import subprocess
import uuid

logger = logging.getLogger(__name__)

SESSION_STATES: dict[str, dict] = {}
SESSION_DIR = os.environ.get("AETEROVA_SESSION_DIR", "/app/data/sessions")


def _load_persisted_llm_config() -> dict:
    try:
        from backend.config import _load_json_config
        cfg = _load_json_config()
        return cfg.get("llm", {})
    except Exception:
        return {}


def _initial_session() -> dict:
    llm_cfg = _load_persisted_llm_config()
    has_key = bool(llm_cfg.get("api_key"))
    return {
        "phase": "welcome",
        "company_name": None,
        "admin_email": None,
        "departments": [],
        "discovered_agents": [],
        "connected_agents": [],
        "created_agents": [],
        "steps_completed": set(),
        "llm_config": llm_cfg,
        "has_llm": has_key,
        "knowledge_cache": [],
    }


def _get_session(session_id: str) -> dict:
    if session_id not in SESSION_STATES:
        saved = _load_session(session_id)
        SESSION_STATES[session_id] = saved if saved else _initial_session()
    return SESSION_STATES[session_id]


def _session_path(session_id: str) -> str:
    safe = session_id.replace("/", "_").replace("..", "_")
    return os.path.join(SESSION_DIR, f"{safe}.json")


def _save_session(session_id: str, session: dict) -> str:
    os.makedirs(SESSION_DIR, exist_ok=True)
    data = dict(session)
    data["steps_completed"] = list(data.get("steps_completed", set()))
    data["_saved_at"] = __import__("time").time()
    path = _session_path(session_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return path


def _load_session(session_id: str) -> dict | None:
    path = _session_path(session_id)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data["steps_completed"] = set(data.get("steps_completed", []))
        data.pop("_saved_at", None)
        return data
    except Exception:
        return None


def _delete_session(session_id: str):
    path = _session_path(session_id)
    if os.path.isfile(path):
        os.remove(path)


def _list_saved_sessions() -> list[dict]:
    os.makedirs(SESSION_DIR, exist_ok=True)
    sessions = []
    for fname in sorted(os.listdir(SESSION_DIR)):
        if fname.endswith(".json"):
            sid = fname[:-5]
            path = os.path.join(SESSION_DIR, fname)
            try:
                mtime = os.path.getmtime(path)
                sessions.append({"session_id": sid, "saved_at": mtime})
            except Exception:
                pass
    return sessions


async def handle_dialog(session_id: str, user_input: str) -> list[dict]:
    session = _get_session(session_id)
    msgs = []

    command = user_input.strip().lower()

    if command in ("/start", "/help", "帮助", "开始"):
        return [_welcome(session)]
    if command in ("/status", "状态"):
        return [_status(session)]
    if command in ("/reset", "重置"):
        SESSION_STATES[session_id] = _initial_session()
        session = _get_session(session_id)
        _delete_session(session_id)
        return [_welcome(session)]

    if command in ("/save", "保存"):
        path = _save_session(session_id, session)
        return [{"type": "text", "content": f"✅ 会话已保存：`{path}`\n明天输入 `/load` 即可恢复。"}]

    if command in ("/load", "恢复"):
        saved = _load_session(session_id)
        if saved:
            SESSION_STATES[session_id] = saved
            session = saved
            return [{"type": "text", "content": "✅ 会话已恢复，欢迎回来！"}, _status(session)]
        return [{"type": "text", "content": "❌ 未找到已保存的会话。"}]

    if command in ("/sessions", "会话"):
        sessions = _list_saved_sessions()
        if not sessions:
            return [{"type": "text", "content": "没有已保存的会话。输入 `/save` 保存当前会话。"}]
        lines = ["📋 **已保存的会话**\n"]
        for s in sessions:
            ts = __import__("time").strftime("%m-%d %H:%M", __import__("time").localtime(s["saved_at"]))
            lines.append(f"• `{s['session_id'][:8]}...` — {ts}")
        lines.append("\n输入 `/load` 恢复当前会话，或 `/load <ID>` 恢复指定会话。")
        return [{"type": "text", "content": "\n".join(lines)}]

    if command.startswith("/load "):
        saved_id = command[6:].strip()
        saved = _load_session(saved_id)
        if saved:
            SESSION_STATES[saved_id] = saved
            session = saved
            return [{"type": "text", "content": f"✅ 已恢复会话 {saved_id[:8]}..."}, _status(session)]
        return [{"type": "text", "content": f"❌ 未找到会话 {saved_id[:8]}..."}]

    if command in ("llm", "设置llm", "配置llm", "模型"):
        session["phase"] = "llm_setup"
        session["llm_step"] = "provider"
        return [_llm_setup_prompt(session)]

    if command in ("查询知识", "知识", "知识库"):
        return await _handle_knowledge_query(session, msgs)

    if command in ("管理", "系统管理", "运维"):
        session["phase"] = "sys_mgmt"
        return [_sys_mgmt_prompt(session)]

    if session["phase"] == "welcome":
        if any(w in command for w in ("组织", "部门", "架构", "org")):
            session["phase"] = "org_setup"
            return [_org_setup_prompt(session)]
        if any(w in command for w in ("agent", "代理", "员工", "hermes", "openclaw")):
            session["phase"] = "agent_discovery"
            return [_agent_discovery_prompt(session)]
        if any(w in command for w in ("初始化", "bootstrap", "安装", "配置")):
            return [_run_bootstrap(session)]

    if session["phase"] == "org_setup":
        return await _handle_org_input(session, command, msgs, user_input=user_input)
    if session["phase"] == "agent_discovery":
        return await _handle_agent_discovery(session, command, msgs)
    if session["phase"] == "agent_creation":
        return await _handle_agent_creation(session, command, msgs)
    if session["phase"] == "llm_setup":
        return await _handle_llm_setup(session, command, msgs)
    if session["phase"] == "sys_mgmt":
        return await _handle_sys_mgmt(session, command, msgs)

    if session.get("has_llm") or session.get("connected_agents"):
        result = await _consult_llm(session, user_input)
        if result:
            return [{"type": "text", "content": result}]
        result = await _consult_hermes_only(session, user_input)
        if result:
            return [{"type": "text", "content": result}]

    return [_general_response(session, command)]


def _welcome(session: dict) -> dict:
    session["phase"] = "welcome"
    msg = (
        "🏢 **欢迎使用 Aeternova 恒衍系统**\n\n"
        "我是 **始祖数字员工**，系统的初始化引导者。我可以帮你：\n\n"
        "1️⃣ **初始化系统** — 运行环境检查与基础安装\n"
        "2️⃣ **组织架构** — 定义公司的部门结构和层级关系\n"
        "3️⃣ **Agent 发现** — 扫描并接入已有数字员工（Hermes、OpenClaw 等）\n"
        "4️⃣ **创建 Agent** — 按需创建新的 AI 数字员工\n"
        "5️⃣ **设置 LLM** — 配置 AI 对话模型（OpenAI、OpenRouter 等）\n"
        "6️⃣ **查询知识库** — 读取系统预设知识\n"
        "7️⃣ **系统管理** — 工单、健康检查、配置管理\n\n"
        "请选择要进行的操作，或直接输入命令：\n"
        "• 输入 `初始化`、`组织`、`agent`、`llm`、`知识`、`管理`\n"
        "• 输入 `状态` 查看当前进度"
    )
    if not session["has_llm"]:
        msg += "\n\n💡 **提示**：输入 `llm` 配置 AI 模型后，我可以更智能地回答你的问题。"
    return {"type": "progenitor_guide", "content": msg}


def _status(session: dict) -> dict:
    lines = ["📊 **系统状态**\n"]
    lines.append(f"- 当前阶段: {session['phase']}")
    lines.append(f"- 公司名称: {session.get('company_name') or '未设置'}")
    lines.append(f"- 部门数量: {len(session.get('departments', []))}")
    lines.append(f"- 已发现 Agent: {len(session.get('discovered_agents', []))}")
    lines.append(f"- 已接入 Agent: {len(session.get('connected_agents', []))}")
    lines.append(f"- 已创建 Agent: {len(session.get('created_agents', []))}")
    lines.append(f"- LLM 已配置: {'✅' if session['has_llm'] else '❌'}")
    if session.get("llm_config", {}).get("provider"):
        c = session["llm_config"]
        lines.append(f"- LLM: {c['provider']} / {c.get('model', '未设置')}")
    lines.append(f"- 知识库条目: {len(session.get('knowledge_cache', []))}")
    lines.append(f"- 已完成步骤: {', '.join(session.get('steps_completed', set())) or '无'}")
    return {"type": "text", "content": "\n".join(lines)}


def _org_setup_prompt(session: dict) -> dict:
    return {
        "type": "progenitor_guide",
        "content": (
            "📋 **组织架构设置**\n\n"
            "请告诉我你的公司部门结构。你可以：\n"
            "• 输入部门名称逐条添加，例如：`技术部`\n"
            "• 输入 `完成` 结束部门添加\n"
            "• 输入 `查看` 查看已添加的部门\n\n"
            "已设置部门：{}\n".format(
                "、".join(session.get("departments", [])) or "（暂无）"
            )
        ),
    }


def _agent_discovery_prompt(session: dict) -> dict:
    discovered = session.get("discovered_agents", [])
    connected = session.get("connected_agents", [])
    msg = (
        "🤖 **Agent 发现与接入**\n\n"
        "系统正在扫描可用的数字员工...\n\n"
    )
    if discovered:
        msg += f"**发现 {len(discovered)} 个可用 Agent：**\n\n"
        for i, a in enumerate(discovered, 1):
            status = "✅ 已接入" if a["name"] in [c["name"] for c in connected] else "⏳ 待接入"
            msg += f"**{i}. {a['name']}** ({a.get('type', '未知')}) {status}\n"
            caps = a.get("capabilities", [])
            if caps:
                msg += f"   - 能力：{'、'.join(caps[:5])}\n"
            protocols = a.get("protocols", [])
            if protocols:
                msg += f"   - 协议：{', '.join(protocols)}\n"
            endpoint = a.get("endpoint") or (a.get("gateway") or {}).get("ws_url", "")
            if endpoint:
                msg += f"   - 端点：`{endpoint}`\n"
            config = a.get("config", {})
            providers = config.get("providers", [])
            if providers:
                msg += f"   - 已配置 {len(providers)} 个 LLM 提供商\n"
            models = a.get("models", [])
            if models:
                model_str = "、".join(models[:3])
                msg += f"   - 模型：{model_str}{'...' if len(models) > 3 else ''}\n"
            msg += "\n"
        msg += "输入 `接入 <名称>` 来接入某个 Agent\n"
    else:
        msg += "当前未发现外部 Agent。你可以：\n"
        msg += "  • 输入 `扫描` 重新扫描\n"
        msg += "  • 输入 `创建` 来创建新的数字员工\n"
        msg += "  • 确保目标 Agent 正在运行（Hermes 默认端口 8642，OpenClaw 默认 18789）\n"
    msg += "\n输入 `创建` 进入 Agent 创建向导"
    return {"type": "text", "content": msg}


async def _handle_org_input(session: dict, command: str, msgs: list, user_input: str = "") -> list[dict]:
    raw = user_input or command
    if command == "完成":
        depts = session.get("departments", [])
        if not depts:
            msgs.append({"type": "text", "content": "你还没有添加任何部门，请至少添加一个。"})
            msgs.append(_org_setup_prompt(session))
            return msgs
        session["steps_completed"].add("组织架构")
        session["phase"] = "welcome"
        msgs.append({
            "type": "progenitor_guide",
            "content": (
                f"✅ **组织架构已设置**\n\n"
                f"已创建以下部门：{'、'.join(depts)}\n\n"
                f"接下来你可以：\n"
                f"• 输入 `agent` 来发现或创建数字员工\n"
                f"• 输入 `初始化` 运行系统安装\n"
                f"• 直接开始对话"
            ),
        })
        return msgs
    if command == "查看":
        depts = session.get("departments", [])
        msgs.append({
            "type": "text",
            "content": f"当前部门：{'、'.join(depts) if depts else '（暂无）'}",
        })
        return msgs
    if command.startswith("删除 "):
        name = command[3:].strip()
        depts = session.get("departments", [])
        if name in depts:
            session["departments"] = [d for d in depts if d != name]
            msgs.append({"type": "text", "content": f"已删除部门：{name}"})
        else:
            msgs.append({"type": "text", "content": f"未找到部门：{name}"})
        return msgs

    dept_name = raw.strip()
    session.setdefault("departments", []).append(dept_name)
    count = len(session["departments"])
    msg = {
        "type": "progenitor_guide",
        "content": (
            f"✅ 已添加部门：{dept_name}（当前共 {count} 个）\n"
            f"继续添加其他部门，或输入 `完成` 结束"
        ),
    }
    return [msg]


async def _handle_agent_discovery(session: dict, command: str, msgs: list) -> list[dict]:
    _ensure_discovered_agents(session)

    if command == "扫描":
        discovered = _scan_external_agents()
        session["discovered_agents"] = discovered
        msgs.append({"type": "text", "content": f"扫描完成，发现 {len(discovered)} 个 Agent。"})
        msgs.append(_agent_discovery_prompt(session))
        return msgs

    if command.startswith("接入 "):
        name = command[3:].strip()
        discovered = session.get("discovered_agents", [])
        match = next((a for a in discovered if a["name"].lower() == name.lower()), None)
        if match:
            result = await _connect_agent(match)
            if result["success"]:
                session.setdefault("connected_agents", []).append(match)
                msgs.append({
                    "type": "progenitor_guide",
                    "content": f"✅ 已成功接入 {match['name']}！{result.get('message', '')}",
                })
            else:
                msgs.append({
                    "type": "text",
                    "content": f"❌ 接入 {match['name']} 失败：{result.get('error', '未知错误')}",
                })
        else:
            msgs.append({"type": "text", "content": f"未找到 Agent「{name}」。输入 `扫描` 重新发现。"})
        return msgs

    if command == "创建":
        session["phase"] = "agent_creation"
        session["creation_step"] = "name"
        msgs.append(_agent_creation_prompt(session))
        return msgs

    return [_agent_discovery_prompt(session)]


def _agent_creation_prompt(session: dict) -> dict:
    step = session.get("creation_step", "name")
    prompts = {
        "name": "请输入新 Agent 的名称：",
        "level": "请选择所属层级：`集团`、`公司` 或 `部门`",
        "role": "请选择角色：`执行员`、`协调员`、`分析师`、`管理员` 或 `自定义`",
        "capabilities": "请输入能力标签（逗号分隔，如：数据分析, 报告生成）：",
        "confirm": "确认创建该 Agent？输入 `是` 确认，`否` 取消",
    }
    preview = _agent_preview(session)
    content = f"🆕 **创建新的数字员工**\n\n{preview}\n\n{prompts.get(step, '请输入：')}"
    return {"type": "progenitor_guide", "content": content}


def _agent_preview(session: dict) -> str:
    data = session.get("creation_data", {})
    lines = ["当前配置："]
    if data.get("name"):
        lines.append(f"  • 名称：{data['name']}")
    if data.get("level"):
        lines.append(f"  • 层级：{data['level']}")
    if data.get("role"):
        lines.append(f"  • 角色：{data['role']}")
    if data.get("capabilities"):
        lines.append(f"  • 能力：{data['capabilities']}")
    return "\n".join(lines)


async def _handle_agent_creation(session: dict, command: str, msgs: list) -> list[dict]:
    step = session.get("creation_step", "name")
    data = session.setdefault("creation_data", {})

    if step == "name":
        data["name"] = command
        session["creation_step"] = "level"
        msgs.append(_agent_creation_prompt(session))
        return msgs

    if step == "level":
        valid = ("集团", "公司", "部门")
        if command not in valid:
            msgs.append({"type": "text", "content": f"请选择有效层级：{'、'.join(valid)}"})
            msgs.append(_agent_creation_prompt(session))
            return msgs
        data["level"] = command
        session["creation_step"] = "role"
        msgs.append(_agent_creation_prompt(session))
        return msgs

    if step == "role":
        valid = ("执行员", "协调员", "分析师", "管理员", "自定义")
        if command not in valid:
            msgs.append({"type": "text", "content": f"请选择有效角色：{'、'.join(valid)}"})
            msgs.append(_agent_creation_prompt(session))
            return msgs
        data["role"] = command
        session["creation_step"] = "capabilities"
        msgs.append(_agent_creation_prompt(session))
        return msgs

    if step == "capabilities":
        data["capabilities"] = [c.strip() for c in command.split("，" if "，" in command else ",")]
        session["creation_step"] = "confirm"
        msgs.append(_agent_creation_prompt(session))
        return msgs

    if step == "confirm":
        if command in ("是", "yes", "y", "确认"):
            result = await _create_agent(session)
            if result["success"]:
                session.setdefault("created_agents", []).append(data)
                session["steps_completed"].add("创建Agent")
                session["phase"] = "welcome"
                session.pop("creation_data", None)
                session.pop("creation_step", None)
                msgs.append({
                    "type": "progenitor_guide",
                    "content": (
                        f"✅ **Agent 创建成功！**\n\n"
                        f"• 名称：{data['name']}\n"
                        f"• ID：{result['agent_id']}\n"
                        f"• 层级：{data['level']}\n"
                        f"• 角色：{data['role']}\n"
                        f"• 能力：{', '.join(data['capabilities'])}\n\n"
                        "该 Agent 已注册到系统，可以开始分配任务。"
                    ),
                })
            else:
                msgs.append({
                    "type": "text",
                    "content": f"❌ Agent 创建失败：{result.get('error', '未知错误')}",
                })
        else:
            msgs.append({"type": "text", "content": "已取消 Agent 创建。"})
            session["phase"] = "welcome"
            session.pop("creation_data", None)
            session.pop("creation_step", None)
        return msgs

    return [_agent_creation_prompt(session)]


def _general_response(session: dict, command: str) -> dict:
    msg = "🤖 **始祖数字员工**\n\n"
    msg += "我已经收到你的消息。请选择以下功能：\n\n"
    msg += "1️⃣ `初始化` — 运行系统环境检查与安装\n"
    msg += "2️⃣ `组织` — 设置公司组织架构\n"
    msg += "3️⃣ `agent` — 发现、接入或创建数字员工\n"
    msg += "4️⃣ `llm` — 配置 AI 语言模型\n"
    msg += "5️⃣ `知识` — 查询系统知识库\n"
    msg += "6️⃣ `管理` — 系统运维管理\n"
    msg += "7️⃣ `状态` — 查看当前初始化进度\n\n"
    msg += "或者直接描述你需要什么帮助。"

    has_llm = session.get("has_llm", False)
    has_hermes = any("hermes" in a.get("name", "").lower() for a in session.get("connected_agents", []))

    if has_hermes:
        msg += "\n\n💡 Hermes 顾问已就绪，复杂问题将自动转 Hermes 处理。"
    elif has_llm:
        msg += "\n\n💡 LLM 已配置，我可以直接回答你的问题。"
    else:
        msg += "\n\n💡 输入 `llm` 配置 AI 模型，获得更智能的回复。"

    return {"type": "progenitor_guide", "content": msg}


def _run_bootstrap(session: dict) -> dict:
    return {
        "type": "progenitor_guide",
        "content": (
            "🚀 **启动系统初始化**\n\n"
            "始祖数字员工将执行以下步骤：\n"
            "1️⃣ 环境检查 — 验证系统依赖\n"
            "2️⃣ 依赖安装 — 安装必要的服务组件\n"
            "3️⃣ 系统配置 — 初始化系统参数\n"
            "4️⃣ 知识种子 — 注入初始领域知识\n"
            "5️⃣ 引导配置 — 完成初始化设置\n\n"
            "输入 `确认` 开始初始化，或先完成组织架构设置。"
        ),
    }


def _scan_external_agents() -> list[dict]:
    discovered = []
    _discover_hermes(discovered)
    _discover_openclaw(discovered)
    _discover_a2a_agents(discovered)
    _discover_mdns_agents(discovered)
    return discovered


def _discover_hermes(discovered: list[dict]):
    info = {"name": "Hermes", "protocols": [], "capabilities": [], "connect_modes": []}

    hermes_path = shutil.which("hermes")
    if not hermes_path:
        for c in ("/usr/local/bin/hermes", "/usr/bin/hermes", os.path.expanduser("~/.local/bin/hermes")):
            if os.path.isfile(c) and os.access(c, os.X_OK):
                hermes_path = c
                break

    # 1) Hermes ACP — subprocess Agent Client Protocol
    if hermes_path:
        info["path"] = hermes_path
        info["protocols"].append("ACP")
        info["connect_modes"].append({"mode": "acp", "command": f"{hermes_path} -p bot2 acp"})
        _probe_hermes_models_from_binary(hermes_path, info)

    # 2) Hermes API Server — OpenAI-compatible HTTP endpoint (default port 8642)
    api_info = _probe_hermes_api_server(8642)
    if api_info:
        info.setdefault("api_endpoints", []).append(api_info)
        info["protocols"].append("OpenAI HTTP")
        info["connect_modes"].append({"mode": "http", "endpoint": api_info["base_url"], "api_key": "change-me-local-dev"})
        info["capabilities"].extend(api_info.get("capabilities", []))

    # 3) Probe other common Hermes ports
    for port in (8000, 8080, 8642):
        if port == 8642 and api_info:
            continue
        pi = _probe_openai_endpoint(f"http://127.0.0.1:{port}")
        if pi:
            info.setdefault("api_endpoints", []).append(pi)
            info["protocols"].append("OpenAI HTTP")
            info["connect_modes"].append({"mode": "http", "endpoint": pi["base_url"]})

    # 4) Hermes config file discovery
    hermes_config = _read_hermes_config()
    if hermes_config:
        info["config"] = hermes_config
        for prov in hermes_config.get("providers", []):
            if prov.get("base_url"):
                pi = _probe_openai_endpoint(prov["base_url"])
                if pi:
                    info.setdefault("api_endpoints", []).append(pi)

    if info.get("path") or info.get("api_endpoints"):
        default_caps = ["深度推理", "代码执行", "搜索", "记忆"]
        info["capabilities"] = list(dict.fromkeys(info.get("capabilities", []) + default_caps))
        info["type"] = "深度推理 Agent"
        discovered.append(info)


def _probe_hermes_models_from_binary(path: str, info: dict):
    try:
        result = subprocess.run([path, "model", "--list-models"], capture_output=True, text=True, timeout=15)
        if result.returncode == 0:
            models = [m.strip() for m in result.stdout.strip().split("\n") if m.strip()]
            if models:
                info["models"] = models
                info["capabilities"].append(f"支持 {len(models)} 个模型")
    except Exception:
        pass


def _read_hermes_config() -> dict | None:
    config_paths = [
        os.path.expanduser("~/.hermes/config.yaml"),
        os.path.expanduser("~/.config/hermes/config.yaml"),
        "/etc/hermes/config.yaml",
    ]
    for path in config_paths:
        if os.path.isfile(path):
            try:
                import yaml
                with open(path) as f:
                    cfg = yaml.safe_load(f)
                    if cfg:
                        providers = []
                        for pname, pcfg in cfg.get("providers", {}).items():
                            providers.append({"name": pname, "base_url": pcfg.get("api", ""), "model": pcfg.get("default_model", "")})
                        return {"config_path": path, "providers": providers}
            except Exception:
                pass
    # fallback: try toml
    for path in config_paths:
        toml_path = path.replace(".yaml", ".toml").replace(".yml", ".toml")
        if os.path.isfile(toml_path):
            try:
                import tomllib
                with open(toml_path, "rb") as f:
                    return {"config_path": toml_path, "raw": tomllib.load(f)}
            except Exception:
                pass
    return None


def _probe_hermes_api_server(port: int) -> dict | None:
    base = f"http://127.0.0.1:{port}"
    result = {"base_url": base, "capabilities": []}

    # Check /v1/models — Hermes API server always exposes this
    models = _http_get_json(f"{base}/v1/models", timeout=2)
    if models is not None:
        model_list = models.get("data", [])
        if model_list:
            names = [m.get("id", "") for m in model_list if m.get("id")]
            result["models"] = names
            result["capabilities"].append(f"已加载 {len(names)} 个模型")

    # Check /v1/capabilities — Hermes-specific
    caps = _http_get_json(f"{base}/v1/capabilities", timeout=2)
    if caps is not None:
        for key in ("streaming", "cancellation", "sessions", "tools"):
            if caps.get(key):
                result["capabilities"].append(f"支持 {key}")
        result["server_info"] = caps

    # Check /health — generic
    health = _http_get_json(f"{base}/health", timeout=2)
    if health is not None:
        result["health"] = health

    return result if result.get("models") or result.get("server_info") else None


def _probe_openai_endpoint(base_url: str) -> dict | None:
    result = {"base_url": base_url}
    models = _http_get_json(f"{base_url}/v1/models", timeout=2)
    if models is not None:
        model_list = models.get("data", [])
        if model_list:
            result["models"] = [m.get("id", "") for m in model_list if m.get("id")]
        return result
    # try without /v1 prefix
    models2 = _http_get_json(f"{base_url}/models", timeout=2)
    if models2 is not None:
        result["models"] = [m.get("id", "") for m in models2.get("data", []) if m.get("id")]
        return result
    return None


def _http_get_json(url: str, timeout: int = 3) -> dict | None:
    try:
        import urllib.request
        req = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
        resp = urllib.request.urlopen(req, timeout=timeout)
        if resp.status == 200:
            import json
            return json.loads(resp.read().decode())
    except Exception:
        pass
    return None


def _discover_openclaw(discovered: list[dict]):
    info = {"name": "OpenClaw", "protocols": [], "capabilities": [], "connect_modes": []}

    openclaw_path = shutil.which("openclaw")
    if not openclaw_path:
        for c in ("/usr/local/bin/openclaw", "/usr/bin/openclaw", os.path.expanduser("~/.local/bin/openclaw")):
            if os.path.isfile(c) and os.access(c, os.X_OK):
                openclaw_path = c
                break

    # 1) OpenClaw ACP — subprocess Agent Client Protocol
    if openclaw_path:
        info["path"] = openclaw_path
        info["protocols"].append("ACP")
        info["connect_modes"].append({"mode": "acp", "command": f"{openclaw_path} acp --profile=default"})

    # 2) OpenClaw Gateway WebSocket — default port 18789
    ws_info = _probe_openclaw_gateway()
    if ws_info:
        info["gateway"] = ws_info
        info["protocols"].append("Gateway WebSocket")
        info["connect_modes"].append({"mode": "gateway_ws", "endpoint": ws_info.get("ws_url", "ws://127.0.0.1:18789")})

    # 3) OpenClaw config file discovery
    oc_config = _read_openclaw_config()
    if oc_config:
        info["config"] = oc_config
        for agent_cfg in oc_config.get("agents", {}).get("list", []):
            workspace = agent_cfg.get("workspace", "")
            if workspace:
                info["capabilities"].append(f"工作区: {os.path.basename(workspace)}")

    if info.get("path") or info.get("gateway"):
        default_caps = ["代码执行", "文件操作", "网络访问", "浏览器自动化"]
        info["capabilities"] = list(dict.fromkeys(info.get("capabilities", []) + default_caps))
        info["type"] = "通用执行 Agent"
        discovered.append(info)


def _probe_openclaw_gateway() -> dict | None:
    ws_url = "ws://127.0.0.1:18789"
    http_url = "http://127.0.0.1:18789"
    result = {"ws_url": ws_url}

    # Check if port is listening
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2)
    try:
        if s.connect_ex(("127.0.0.1", 18789)) != 0:
            return None
    finally:
        s.close()

    # Try to get agents list via HTTP
    agents = _http_get_json(f"{http_url}/v1/agents", timeout=3)
    if agents is not None:
        agent_list = agents.get("agents", [])
        if agent_list:
            result["agents"] = agent_list
            result["agent_count"] = len(agent_list)

    # Try A2A Agent Card
    card = _http_get_json(f"{http_url}/.well-known/agent-card.json", timeout=2)
    if card is None:
        card = _http_get_json(f"{http_url}/.well-known/agent.json", timeout=2)
    if card is not None:
        result["agent_card"] = card
        result["capabilities"] = card.get("capabilities", [])

    return result


def _read_openclaw_config() -> dict | None:
    config_paths = [
        os.path.expanduser("~/.openclaw/openclaw.json"),
        ".openclaw/openclaw.json",
        os.path.expanduser("~/.config/openclaw/openclaw.json"),
    ]
    for path in config_paths:
        abspath = os.path.abspath(os.path.expanduser(path))
        if os.path.isfile(abspath):
            try:
                import json
                with open(abspath) as f:
                    return json.load(f)
            except Exception:
                pass
    return None


def _discover_a2a_agents(discovered: list[dict]):
    """Agent-to-Agent protocol discovery via well-known endpoint."""
    well_known_urls = [
        "http://127.0.0.1/.well-known/agent-card.json",
        "http://127.0.0.1/.well-known/agent.json",
        "http://127.0.0.1/.well-known/agent-discovery.json",
        "http://127.0.0.1:8000/.well-known/agent-card.json",
    ]
    for url in well_known_urls:
        card = _http_get_json(url, timeout=2)
        if card is not None:
            name = card.get("name", card.get("agent", "A2A Agent"))
            discovered.append({
                "name": f"A2A: {name}",
                "type": "A2A Agent",
                "endpoint": url.rsplit("/.well-known", 1)[0],
                "protocols": ["A2A"],
                "capabilities": card.get("capabilities", ["Agent-to-Agent 通信"]),
                "discovery_method": "well-known",
                "connect_modes": [{"mode": "a2a_http", "endpoint": url.rsplit("/.well-known", 1)[0]}],
            })
            return  # only one A2A agent per host for now


def _discover_mdns_agents(discovered: list[dict]):
    """Discover agents via mDNS/Bonjour (same LAN)."""
    try:
        import socket
        # Probe common agent ports using TCP connect scan
        # Aeternova backend, Hermes API, OpenClaw Gateway, A2A Gateway
        targets = [
            (8000, "Aeternova API"),
            (8642, "Hermes API Server"),
            (18789, "OpenClaw Gateway"),
            (18765, "Aeternova E2E"),
            (8080, "Aeternova Frontend"),
        ]
        for port, name in targets:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(1)
            try:
                if s.connect_ex(("127.0.0.1", port)) == 0:
                    base = f"http://127.0.0.1:{port}"
                    models = _http_get_json(f"{base}/v1/models", timeout=1)
                    if models is not None:
                        discovered.append({
                            "name": f"OpenAI-compatible ({name})",
                            "type": "HTTP Agent",
                            "endpoint": base,
                            "protocols": ["OpenAI HTTP"],
                            "capabilities": ["HTTP API"],
                            "discovery_method": "mDNS/port_scan",
                            "connect_modes": [{"mode": "http", "endpoint": base}],
                        })
            except Exception:
                pass
            finally:
                s.close()
    except Exception:
        pass


async def _connect_agent(agent_info: dict) -> dict:
    try:
        from backend.agent_runtime.adapter.registry import adapter_registry
        name = agent_info.get("name", "unknown")
        connect_modes = agent_info.get("connect_modes", [])

        # Try each connection mode in priority order
        for mode in connect_modes:
            result = await _try_connect_mode(name, mode)
            if result["success"]:
                return result

        # Fallback: try legacy connection based on name
        return await _legacy_connect(agent_info)

    except Exception as e:
        logger.warning("Failed to connect agent %s: %s", agent_info.get("name", "unknown"), e)
        return {"success": False, "error": str(e)}


async def _try_connect_mode(name: str, mode: dict) -> dict:
    from backend.agent_runtime.adapter.registry import adapter_registry
    mode_type = mode.get("mode", "")

    try:
        if mode_type == "acp":
            from backend.agent_runtime.adapter.acp_adapter import ACPAdapter
            command = mode.get("command", "").split()
            adapter = ACPAdapter(agent_id=f"{name.lower()}-acp", command=command, name=name)

        elif mode_type == "http":
            from backend.agent_runtime.adapter.http_adapter import HTTPAdapter
            endpoint = mode.get("endpoint", "").rstrip("/")
            api_key = mode.get("api_key", "change-me-local-dev")
            adapter = HTTPAdapter(agent_id=f"{name.lower()}-http", base_url=endpoint, api_key=api_key, model="hermes-agent", name=name)

        elif mode_type == "gateway_ws":
            from backend.agent_runtime.adapter.http_adapter import HTTPAdapter
            endpoint = mode.get("endpoint", "ws://127.0.0.1:18789").replace("ws://", "http://").replace("wss://", "https://")
            adapter = HTTPAdapter(agent_id=f"{name.lower()}-gw", base_url=endpoint, api_key="", model="openclaw-agent", name=name)

        elif mode_type == "a2a_http":
            from backend.agent_runtime.adapter.http_adapter import HTTPAdapter
            endpoint = mode.get("endpoint", "http://127.0.0.1").rstrip("/")
            adapter = HTTPAdapter(agent_id=f"{name.lower()}-a2a", base_url=endpoint, api_key="", model="a2a-agent", name=name)

        else:
            return {"success": False, "error": f"Unknown mode: {mode_type}"}

        await adapter.initialize()
        adapter_registry.register(name, adapter)
        return {"success": True, "message": f"已通过 {mode_type} 模式接入 {name}"}

    except Exception as e:
        return {"success": False, "error": f"{mode_type}: {e}"}


async def _legacy_connect(agent_info: dict) -> dict:
    from backend.agent_runtime.adapter.registry import adapter_registry
    name = agent_info.get("name", "unknown")
    path = agent_info.get("path", "")

    try:
        if "Hermes" in name:
            from backend.agent_runtime.adapter.hermes_adapter import HermesAdapter
            adapter = HermesAdapter(agent_id="hermes", hermes_bin=path or "hermes", profile="bot2", name=name)
        elif "OpenClaw" in name:
            from backend.agent_runtime.adapter.openclaw_adapter import OpenClawAdapter
            adapter = OpenClawAdapter(agent_id="openclaw", openclaw_bin=path or "openclaw", profile="default", name=name)
        elif "HTTP" in agent_info.get("type", ""):
            from backend.agent_runtime.adapter.http_adapter import HTTPAdapter
            adapter = HTTPAdapter(agent_id=name.lower(), base_url=agent_info.get("endpoint", ""), name=name)
        else:
            from backend.agent_runtime.adapter.acp_adapter import ACPAdapter
            adapter = ACPAdapter(agent_id=name.lower(), command=[path] if path else [name.lower(), "acp"], name=name)

        await adapter.initialize()
        adapter_registry.register(name, adapter)
        return {"success": True, "message": f"已通过默认模式接入 {name}"}

    except Exception as e:
        return {"success": False, "error": str(e)}


async def _create_agent(session: dict) -> dict:
    data = session.get("creation_data", {})
    try:
        from backend.tools._sys_bootstrap_agent import call as create_agent
        result = await create_agent(
            name=data.get("name"),
            level=data.get("level", "部门"),
            role=data.get("role", "执行员"),
            capabilities=data.get("capabilities", []),
        )
        if result.get("status") == "ok":
            agent = result["agent"]
            try:
                from backend.agent_manager.skill_system import install_cold_start_skill
                install_cold_start_skill(agent_id=agent["id"], agent_name=agent.get("name", "agent"))
            except Exception:
                pass
            return {"success": True, "agent_id": agent["id"], "agent": agent}
        return {"success": False, "error": result.get("error", "创建失败")}
    except Exception as e:
        logger.warning("Failed to create agent: %s", e)
        return {"success": False, "error": str(e)}


# ═══════════════════════════════════════════════
# 1. LLM 配置引导
# ═══════════════════════════════════════════════

LLM_PROVIDERS = {
    "openai": {"label": "OpenAI", "default_base": "https://api.openai.com/v1", "default_model": "gpt-4o"},
    "openrouter": {"label": "OpenRouter", "default_base": "https://openrouter.ai/api/v1", "default_model": "openai/gpt-4o"},
    "anthropic": {"label": "Anthropic", "default_base": "https://api.anthropic.com/v1", "default_model": "claude-3-5-sonnet-20241022"},
    "deepseek": {"label": "DeepSeek", "default_base": "https://api.deepseek.com/v1", "default_model": "deepseek-chat"},
    "custom": {"label": "自定义", "default_base": "", "default_model": ""},
}


def _llm_setup_prompt(session: dict) -> dict:
    step = session.get("llm_step", "provider")
    llm = session.get("llm_config", {})

    if step == "provider":
        opts = "\n".join(f"  • `{k}` — {v['label']}" for k, v in LLM_PROVIDERS.items())
        return {
            "type": "progenitor_guide",
            "content": (
                "🤖 **配置 AI 语言模型（LLM）**\n\n"
                "始祖数字员工需要接入 AI 模型才能进行智能对话和深度分析。\n"
                "请选择 LLM 提供商：\n\n"
                f"{opts}\n\n"
                "例如输入：`openai` 或 `openrouter`"
            ),
        }

    if step == "api_key":
        return {
            "type": "progenitor_guide",
            "content": (
                f"请输入 **{LLM_PROVIDERS.get(llm.get('provider',''),{}).get('label',llm.get('provider',''))}** 的 API Key：\n\n"
                "• 输入你的 API Key\n"
                "• 或输入 `跳过` 稍后设置\n"
                "• 输入 `/back` 返回上一步"
            ),
        }

    if step == "base_url":
        default = llm.get("base_url") or LLM_PROVIDERS.get(llm.get("provider", ""), {}).get("default_base", "")
        return {
            "type": "progenitor_guide",
            "content": (
                "请输入 API 基础地址（Base URL）：\n\n"
                f"默认值：`{default}`\n"
                "• 直接回车使用默认值\n"
                "• 或输入自定义地址\n"
                "• 输入 `/back` 返回上一步"
            ),
        }

    if step == "model":
        default = llm.get("model") or LLM_PROVIDERS.get(llm.get("provider", ""), {}).get("default_model", "")
        return {
            "type": "progenitor_guide",
            "content": (
                "请输入模型名称：\n\n"
                f"默认值：`{default}`\n"
                "• 直接回车使用默认模型\n"
                "• 或输入其他模型名\n"
                "• 输入 `/back` 返回上一步"
            ),
        }

    return {"type": "text", "content": "LLM 配置已完成。"}


async def _handle_llm_setup(session: dict, command: str, msgs: list) -> list[dict]:
    step = session.get("llm_step", "provider")
    llm = session.setdefault("llm_config", {})

    if command == "/back":
        prev = {"api_key": "provider", "base_url": "api_key", "model": "base_url", "test": "model"}
        session["llm_step"] = prev.get(step, "provider")
        msgs.append(_llm_setup_prompt(session))
        return msgs

    if step == "provider":
        if command not in LLM_PROVIDERS:
            msgs.append({"type": "text", "content": f"请选择有效提供商：{', '.join(LLM_PROVIDERS.keys())}"})
            msgs.append(_llm_setup_prompt(session))
            return msgs
        llm["provider"] = command
        llm["base_url"] = LLM_PROVIDERS[command]["default_base"]
        llm["model"] = LLM_PROVIDERS[command]["default_model"]
        session["llm_step"] = "api_key"
        msgs.append(_llm_setup_prompt(session))
        return msgs

    if step == "api_key":
        if command == "跳过":
            session["llm_step"] = "test"
            msgs.append({"type": "text", "content": "已跳过 API Key 设置。部分功能可能受限。"})
            msgs.append(_llm_setup_prompt(session))
            return msgs
        llm["api_key"] = command
        session["llm_step"] = "base_url"
        msgs.append(_llm_setup_prompt(session))
        return msgs

    if step == "base_url":
        if command not in ("", "/skip"):
            llm["base_url"] = command
        session["llm_step"] = "model"
        msgs.append(_llm_setup_prompt(session))
        return msgs

    if step == "model":
        if command not in ("", "/skip"):
            llm["model"] = command
        session["llm_step"] = "test"
        result = await _test_llm_connection(llm)
        if result["ok"]:
            session["has_llm"] = True
            session["steps_completed"].add("配置LLM")
            session["phase"] = "welcome"
            _persist_llm_config(llm)
            msgs.append({
                "type": "progenitor_guide",
                "content": (
                    f"✅ **LLM 配置成功！**\n\n"
                    f"• 提供商：{llm.get('provider', '')}\n"
                    f"• 模型：{llm.get('model', '')}\n"
                    f"• 端点：{llm.get('base_url', '')}\n\n"
                    f"配置已保存到配置文件，系统重启后仍然有效。\n"
                    f"现在我可以使用 AI 进行智能对话了。输入你的问题试试！"
                ),
            })
        else:
            msgs.append({
                "type": "text",
                "content": (
                    f"⚠️ LLM 连接测试失败：{result.get('error', '未知错误')}\n\n"
                    "你可以：\n"
                    "• 输入 `/back` 修改配置\n"
                    "• 输入 `确认` 仍然保存此配置\n"
                    "• 输入 `取消` 放弃配置"
                ),
            })
        return msgs

    if step == "test":
        if command in ("确认", "save", "yes"):
            session["has_llm"] = True
            session["steps_completed"].add("配置LLM")
            session["phase"] = "welcome"
            msgs.append({"type": "text", "content": "✅ LLM 配置已保存。"})
        else:
            session["llm_step"] = "provider"
            session["phase"] = "welcome"
            msgs.append({"type": "text", "content": "已取消 LLM 配置。"})
        return msgs

    msgs.append(_llm_setup_prompt(session))
    return msgs


async def _test_llm_connection(llm: dict) -> dict:
    try:
        from langchain_openai import ChatOpenAI
        model = ChatOpenAI(
            model=llm.get("model", "gpt-4o"),
            api_key=llm.get("api_key", ""),
            base_url=llm.get("base_url", "https://api.openai.com/v1"),
            temperature=0,
            max_tokens=64,
        )
        resp = await model.ainvoke([{"role": "user", "content": "回复 OK 即可"}])
        if resp and resp.content:
            return {"ok": True, "response": resp.content}
        return {"ok": False, "error": "模型无返回"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ═══════════════════════════════════════════════
# 2. 知识库查询
# ═══════════════════════════════════════════════

async def _handle_knowledge_query(session: dict, msgs: list) -> list[dict]:
    knowledge = await _query_system_knowledge()
    session["knowledge_cache"] = knowledge

    if not knowledge:
        msgs.append({
            "type": "text",
            "content": (
                "📚 **系统知识库**\n\n"
                "当前知识库为空。请先运行 `初始化` 来播种知识。\n\n"
                "系统预设知识包括：\n"
                "• Aeternova 系统配置规则\n"
                "• AI 数字员工管理规范\n"
                "• 知识分类体系\n"
                "• 工单管理流程\n"
                "• 成本控制策略\n"
                "• 目标对齐机制\n"
                "• 始祖数字员工职责\n"
                "• 数据隔离规则"
            ),
        })
        return msgs

    items = knowledge[:10]
    lines = ["📚 **系统知识库**\n"]
    lines.append(f"共 {len(knowledge)} 条知识条目，显示前 {len(items)} 条：\n")
    for i, item in enumerate(items, 1):
        title = item.get("semantic_repr", item.get("title", "未命名"))
        ktype = item.get("knowledge_type", item.get("category", "一般"))
        lines.append(f"{i}. **{title}**（{ktype}）")

    lines.append("\n输入 `查询 <关键词>` 搜索知识库")
    msgs.append({"type": "text", "content": "\n".join(lines)})
    return msgs


async def _query_system_knowledge() -> list[dict]:
    try:
        svc = _get_system_knowledge_service()
        if svc is None:
            return []
        return await svc.system_knowledge_read(query="", top_k=100)
    except Exception as e:
        logger.warning("Knowledge query failed: %s", e)
        return []


def _get_system_knowledge_service():
    try:
        from backend.knowledge.system_knowledge_service import SystemKnowledgeService
        return SystemKnowledgeService()
    except Exception:
        return None


# ═══════════════════════════════════════════════
# 3. 系统管理
# ═══════════════════════════════════════════════

def _sys_mgmt_prompt(session: dict) -> dict:
    return {
        "type": "progenitor_guide",
        "content": (
            "🔧 **系统管理**\n\n"
            "选择管理操作：\n\n"
            "1️⃣ `工单` — 创建或查看工单\n"
            "2️⃣ `健康` — 运行系统健康检查\n"
            "3️⃣ `初始化` — 系统冷启动与配置\n"
            "4️⃣ `配置` — 查看或修改系统配置\n"
            "5️⃣ `组织` — 管理组织架构\n"
            "6️⃣ `状态` — 查看系统运行状态\n\n"
            "输入对应命令，或 `退出` 返回主菜单。"
        ),
    }


async def _handle_sys_mgmt(session: dict, command: str, msgs: list) -> list[dict]:
    if command == "退出":
        session["phase"] = "welcome"
        msgs.append(_welcome(session))
        return msgs

    if command in ("工单", "ticket"):
        return await _handle_ticket_query(session, command, msgs)

    if command in ("健康", "health", "检查"):
        return await _handle_health_check(session, msgs)

    if command in ("初始化", "bootstrap"):
        msgs.append(_run_bootstrap(session))
        return msgs

    if command in ("配置", "config"):
        msgs.append(await _handle_config_view(session, command))
        return msgs

    if command in ("组织", "org"):
        session["phase"] = "org_setup"
        msgs.append(_org_setup_prompt(session))
        return msgs

    if command in ("状态", "status"):
        msgs.append(_status(session))
        return msgs

    msgs.append({"type": "text", "content": f"未知管理命令 '{command}'。输入 `管理` 查看可用命令。"})
    return msgs


async def _handle_ticket_query(session: dict, command: str, msgs: list) -> list[dict]:
    msgs.append({
        "type": "text",
        "content": (
            "📋 **工单管理**\n\n"
            "可用命令：\n"
            "• `创建工单 <内容>` — 创建新工单（如：`创建工单 测试系统性能`）\n"
            "• `查看工单` — 列出所有工单\n"
            "• `退出` — 返回系统管理\n\n"
            "工单格式：来源=人类指令 / 类型=任务"
        ),
    })
    return msgs


async def _handle_health_check(session: dict, msgs: list) -> list[dict]:
    try:
        from backend.tools import sys_health_check
        result = await sys_health_check()
        status = result.get("status", "unknown")
        details = result.get("components", {})
        lines = ["🏥 **系统健康检查**\n"]
        lines.append(f"总体状态: **{status}**\n")
        for name, info in details.items():
            s = info.get("status", "unknown")
            icon = "✅" if s == "healthy" else "⚠️" if s == "degraded" else "❌"
            lines.append(f"{icon} {name}: {s}")
        if status == "healthy":
            lines.append("\n✅ 系统运行正常，所有组件健康。")
        else:
            lines.append("\n⚠️ 部分组件异常，请检查日志。")
        msgs.append({"type": "text", "content": "\n".join(lines)})
    except Exception as e:
        msgs.append({"type": "text", "content": f"健康检查失败：{e}"})
    return msgs


async def _handle_config_view(session: dict, command: str = "") -> dict:
    lines = ["⚙️ **系统配置**\n"]
    try:
        from backend.config import get_all_config, save_section, reload_settings
        cfg = get_all_config()
        for section, values in cfg.items():
            if isinstance(values, dict):
                lines.append(f"\n**{section}**")
                for k, v in values.items():
                    vstr = str(v)
                    if "key" in k.lower() or "password" in k.lower() or "secret" in k.lower():
                        vstr = vstr[:8] + "..." if len(vstr) > 8 else "***"
                    lines.append(f"  {k}: {vstr}")
            else:
                lines.append(f"  {section}: {values}")

        if command.startswith("配置 "):
            parts = command[3:].strip().split(" ", 1)
            if len(parts) == 2 and "=" in parts[1]:
                section_key = parts[0]
                key_val = parts[1]
                sk = key_val.split("=", 1)
                section_name = section_key.split(".")[0] if "." in section_key else section_key
                if section_name in cfg:
                    save_section(section_name, {sk[0]: sk[1]})
                    reload_settings()
                    lines.append(f"\n✅ 已保存: {section_key}={sk[1]}")

        lines.append("\n---\n输入 `配置 <section>.<key>=<value>` 修改，如：`配置 llm.model=gpt-4o`")
    except Exception as e:
        lines.append(f"  读取失败: {e}")
    return {"type": "text", "content": "\n".join(lines)}


# ═══════════════════════════════════════════════
# 4. Hermes 顾问
# ═══════════════════════════════════════════════

async def _consult_hermes_only(session: dict, query: str) -> str | None:
    connected = session.get("connected_agents", [])
    hermes = next((a for a in connected if "hermes" in a.get("name", "").lower()), None)
    if not hermes:
        return None
    try:
        from backend.agent_runtime.adapter.registry import adapter_registry
        adapter = adapter_registry.get(hermes["name"])
        if not adapter:
            return None
        result = await adapter.execute(query, {"session_id": str(uuid.uuid4()), "source": "progenitor_guide"})
        if result and result.output:
            return result.output.strip()
    except Exception as e:
        logger.debug("Hermes consult failed: %s", e)
    return None


async def _consult_llm(session: dict, query: str) -> str | None:
    try:
        llm = session.get("llm_config", {})
        if not llm.get("api_key"):
            return None
        from langchain_openai import ChatOpenAI
        model = ChatOpenAI(
            model=llm.get("model", "gpt-4o"),
            api_key=llm.get("api_key", ""),
            base_url=llm.get("base_url", "https://api.openai.com/v1"),
            temperature=0.7,
        )
        knowledge = session.get("knowledge_cache", [])
        sys_prompt = (
            "你是 Aeternova 恒衍系统的始祖数字员工（Progenitor Digital Employee），"
            "一个AI原生集团管理系统的初始化和引导智能体。\n\n"
            "你的职责：\n"
            "1. 回答用户关于Aeternova系统的问题\n"
            "2. 引导用户完成系统初始化、组织架构设置、Agent管理\n"
            "3. 提供专业的管理建议和技术支持\n\n"
            "回复风格：专业、清晰、友好，使用中文。\n"
            "如果用户的问题超出你的能力范围，请诚实告知。"
        )
        if knowledge:
            ctx = "\n".join(k.get("semantic_repr", "") for k in knowledge[:5])
            if ctx.strip():
                sys_prompt += f"\n\n以下是系统知识库中的相关信息：\n{ctx}"
        resp = await model.ainvoke([
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": query},
        ])
        if resp and resp.content:
            content = resp.content.strip()
            return f"🤖 **始祖数字员工**\n\n{content}"
    except Exception as e:
        logger.debug("LLM consult failed: %s", e)
    return None


def _persist_llm_config(llm: dict):
    try:
        from backend.config import save_section, reload_settings
        save_section("llm", llm)
        reload_settings()
        logger.info("LLM config persisted to disk")
    except Exception as e:
        logger.warning("Failed to persist LLM config: %s", e)
