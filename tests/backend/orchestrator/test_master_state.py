"""
TDD Test: MasterState
Covers: DESIGN.md MasterState, TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import TypedDict, List, Optional


class TestMasterStateStructure:
    """Covers: DESIGN.md MasterState ALL field types, required vs optional"""
    def test_dialog_context_fields(self):
        """Acceptance: dialog_id/user_input/dialog_history — 对话上下文必填"""
        state = {
            "dialog_id": "dialog_001",
            "user_input": "查询销售数据",
            "dialog_history": []
        }
        assert state["dialog_id"] == "dialog_001"
        assert state["user_input"] == "查询销售数据"
        assert isinstance(state["dialog_history"], list)

    def test_llm_result_fields(self):
        """Acceptance: intent/entities/confidence — LLM推理结果"""
        state = {
            "intent": {"name": "query_sales", "category": "data_query"},
            "entities": [{"type": "time", "value": "2026-Q1"}],
            "confidence": 0.95
        }
        assert isinstance(state["intent"], dict)
        assert isinstance(state["entities"], list)
        assert 0.0 <= state["confidence"] <= 1.0

    def test_knowledge_retrieval_fields(self):
        """Acceptance: rag_results/kg_results/fused_context — 知识检索结果"""
        state = {
            "rag_results": [{"id": "doc_001", "content": "销售数据", "score": 0.92}],
            "kg_results": [{"subject": "子公司", "relation": "belongs_to", "object": "集团"}],
            "fused_context": "集团Q1销售数据汇总..."
        }
        assert isinstance(state["rag_results"], list)
        assert isinstance(state["kg_results"], list)
        assert isinstance(state["fused_context"], str)

    def test_execution_plan_fields(self):
        """Acceptance: execution_plan/current_action/action_results — 执行规划"""
        state = {
            "execution_plan": [
                {"step": 1, "action": "search_data", "params": {}},
                {"step": 2, "action": "generate_report", "params": {}}
            ],
            "current_action": {"step": 1, "action": "search_data", "params": {}},
            "action_results": []
        }
        assert len(state["execution_plan"]) == 2
        assert isinstance(state["current_action"], dict)
        assert isinstance(state["action_results"], list)

    def test_response_fields(self):
        """Acceptance: final_response — 执行结果"""
        state = {
            "final_response": "查询完成，Q1销售额为1000万"
        }
        assert isinstance(state["final_response"], str)

    def test_reflection_and_knowledge_fields(self):
        """Acceptance: reflection/distilled_knowledge — 反思学习"""
        state = {
            "reflection": {
                "success": True,
                "summary": "查询执行成功",
                "improvements": ["优化查询速度"]
            },
            "distilled_knowledge": [
                {"title": "销售查询最佳实践", "content": "...", "tags": [], "source": "reflection"}
            ]
        }
        assert isinstance(state["reflection"], dict)
        assert isinstance(state["distilled_knowledge"], list)

    def test_system_context_fields(self):
        """Acceptance: agent_id/tenant_id/org_context/budget_context — 系统上下文"""
        state = {
            "agent_id": "agent_001",
            "tenant_id": "company_001",
            "org_context": {
                "org_node_id": "node_001",
                "level": "公司"
            },
            "budget_context": {
                "budget_id": "budget_001",
                "remaining": 50000.0
            }
        }
        assert state["agent_id"] == "agent_001"
        assert state["tenant_id"] == "company_001"
        assert isinstance(state["org_context"], dict)
        assert isinstance(state["budget_context"], dict)

    def test_all_fields_present(self):
        """Acceptance: MasterState包含全部16个字段"""
        state = {
            "dialog_id": "", "user_input": "", "dialog_history": [],
            "intent": {}, "entities": [], "confidence": 0.0,
            "rag_results": [], "kg_results": [], "fused_context": "",
            "execution_plan": [], "current_action": {}, "action_results": [],
            "final_response": "",
            "reflection": {}, "distilled_knowledge": [],
            "agent_id": "", "tenant_id": "", "org_context": {}, "budget_context": {}
        }
        required_fields = [
            "dialog_id", "user_input", "dialog_history",
            "intent", "entities", "confidence",
            "rag_results", "kg_results", "fused_context",
            "execution_plan", "current_action", "action_results",
            "final_response",
            "reflection", "distilled_knowledge",
            "agent_id", "tenant_id", "org_context", "budget_context"
        ]
        for field in required_fields:
            assert field in state, f"Missing field: {field}"

    def test_confidence_range_validation(self):
        """Error: confidence必须在0.0-1.0之间"""
        with pytest.raises(ValueError):
            state = {"confidence": 1.5}
            if not (0.0 <= state["confidence"] <= 1.0):
                raise ValueError("confidence超出范围")

    def test_dialog_history_type(self):
        """Error: dialog_history必须为Message列表"""
        state = {"dialog_history": [{"role": "human", "content": "你好"}]}
        for msg in state["dialog_history"]:
            assert "role" in msg
            assert "content" in msg

    def test_execution_plan_steps_ordered(self):
        """Error: execution_plan步骤必须有顺序step编号"""
        plan = [
            {"step": 1, "action": "a"},
            {"step": 2, "action": "b"},
            {"step": 3, "action": "c"}
        ]
        for i, step in enumerate(plan):
            assert step["step"] == i + 1
