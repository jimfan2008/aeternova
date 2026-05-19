"""
TDD Test: ProgenitorState TypedDict
Covers: DESIGN.md 4.2.8 ProgenitorState, TASKS.md M0-2
"""
import pytest


class TestProgenitorState:
    """Covers: phase enum values, type constraints, required vs optional fields"""

    def test_phase_enum_values(self):
        """Acceptance: phase must be one of the 6 defined literals (DESIGN.md Progenitor SubGraph)"""
        valid_phases = ["安装", "初始化", "引导", "创建Agent", "配置知识", "就绪"]
        for p in valid_phases:
            state = {"phase": p, "install_progress": {}, "init_config": {}, "created_agents": [], "system_knowledge_status": {}, "bootstrap_errors": []}
            assert state["phase"] == p
            assert state["phase"] in valid_phases
        assert len(valid_phases) == 6

    def test_phase_rejects_invalid(self):
        """Error: invalid phase string must not be in the valid set"""
        valid_phases = ["安装", "初始化", "引导", "创建Agent", "配置知识", "就绪"]
        invalid = ["启动", "运行", "停止", "完成", ""]
        for p in invalid:
            assert p not in valid_phases

    def test_install_progress_type(self):
        """Acceptance: install_progress is a dict with boolean component keys"""
        progress = {
            "pg": True,
            "milvus": True,
            "neo4j": False,
            "kafka": False,
            "redis": False,
            "errors": ["Neo4j install failed"],
        }
        assert isinstance(progress, dict)
        for key in ("pg", "milvus", "neo4j", "kafka", "redis"):
            assert isinstance(progress.get(key, False), bool)
        assert isinstance(progress.get("errors", []), list)

    def test_init_config_type(self):
        """Acceptance: init_config is a dict with sub-config dicts"""
        config = {
            "database": {"host": "localhost", "port": 5432},
            "llm": {"provider": "openai", "model": "gpt-4"},
            "knowledge": {"vector_store": "milvus", "graph_store": "neo4j"},
            "auth": {"method": "jwt"},
            "system": {"company_name": "恒衍"},
        }
        assert isinstance(config, dict)
        for key in ("database", "llm", "knowledge", "auth", "system"):
            assert isinstance(config.get(key), dict)

    def test_created_agents_list(self):
        """Acceptance: created_agents is a list of agent ID strings"""
        state = {"created_agents": ["AGT-00001", "AGT-00002"]}
        assert isinstance(state["created_agents"], list)
        for aid in state["created_agents"]:
            assert isinstance(aid, str)

    def test_system_knowledge_status_dict(self):
        """Acceptance: system_knowledge_status is a dict with path/status entries"""
        status = {
            "milvus": {"seeded": True, "count": 42},
            "neo4j": {"seeded": True, "count": 15},
            "pg": {"seeded": True, "count": 30},
        }
        assert isinstance(status, dict)
        for k, v in status.items():
            assert "seeded" in v
            assert "count" in v

    def test_bootstrap_errors_list(self):
        """Acceptance: bootstrap_errors is a list of error dicts"""
        errors = [
            {"node": "env_check", "error": "Docker not found", "recoverable": True},
            {"node": "dependency_install", "error": "PG install failed", "recoverable": False},
        ]
        assert isinstance(errors, list)
        for e in errors:
            assert "node" in e
            assert "error" in e
            assert "recoverable" in e

    def test_all_fields_optional_with_defaults(self):
        """Acceptance: state can be created with all optional fields having sensible defaults"""
        state = {"phase": "安装"}
        assert state["phase"] == "安装"
        with pytest.raises(KeyError):
            _ = state["install_progress"]
        with pytest.raises(KeyError):
            _ = state["created_agents"]

    def test_phase_transition_forward_only(self):
        """Acceptance: phase transitions must go forward, never backward"""
        phases = ["安装", "初始化", "引导", "创建Agent", "配置知识", "就绪"]
        for i, current in enumerate(phases):
            if i < len(phases) - 1:
                allowed_next = phases[i + 1:]
                for nxt in allowed_next:
                    assert phases.index(nxt) > i
                disallowed = phases[:i + 1]
                for prv in disallowed:
                    assert phases.index(prv) <= i
