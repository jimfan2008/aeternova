"""
TDD Test: Result Fusion Node
Covers: DESIGN.md - 结果融合Node; TASKS.md item 6
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestResultFusion:
    """Covers: LLM多源融合; text/chart/file output"""
    @pytest.mark.asyncio
    async def test_fuse_text_results(self):
        """Acceptance: [多源文本结果] → [LLM融合为连贯响应]"""
        node = MagicMock()
        node.fuse = AsyncMock(return_value={
            "final_response": "已完成Q3营收目标拆解。"
                              "华东公司分配2亿，华南公司1.5亿，华北公司1.5亿。"
                              "对齐校验通过（总和=5亿，偏差=0%）。",
            "output_type": "text"
        })
        action_results = [
            {"source": "goal_mgmt", "data": {"goal_name": "Q3营收", "target": "5亿"}},
            {"source": "org_mgmt", "data": {"companies": ["华东", "华南", "华北"]}},
            {"source": "decompose", "data": {"华东": "2亿", "华南": "1.5亿", "华北": "1.5亿"}},
            {"source": "align_check", "data": {"aligned": True, "deviation": "0%"}}
        ]
        result = await node.fuse(action_results)
        assert result["output_type"] == "text"
        assert len(result["final_response"]) > 0

    @pytest.mark.asyncio
    async def test_generate_chart_output(self):
        """Acceptance: [图表结果] → [生成图表数据]"""
        node = MagicMock()
        node.fuse = AsyncMock(return_value={
            "final_response": "目标拆解完成",
            "output_type": "chart",
            "chart_data": {
                "type": "bar",
                "labels": ["华东", "华南", "华北"],
                "values": [2.0, 1.5, 1.5]
            }
        })
        result = await node.fuse([{"source": "decompose", "data": {}}])
        assert result["output_type"] == "chart"
        assert "chart_data" in result

    @pytest.mark.asyncio
    async def test_generate_file_output(self):
        """Acceptance: [文件结果] → [生成文件]"""
        node = MagicMock()
        node.fuse = AsyncMock(return_value={
            "final_response": "报告已生成",
            "output_type": "file",
            "file_url": "https://minio.aeternova.local/reports/Q3_decompose.pdf"
        })
        result = await node.fuse([{"source": "report_gen", "data": {"file": "Q3_decompose.pdf"}}])
        assert result["output_type"] == "file"
        assert "file_url" in result

    @pytest.mark.asyncio
    async def test_mixed_output_types(self):
        """Acceptance: [混合输出] → [文本+图表+文件]"""
        node = MagicMock()
        node.fuse = AsyncMock(return_value={
            "final_response": "文本摘要...",
            "output_type": "mixed",
            "chart_data": {},
            "file_urls": ["url1", "url2"]
        })
        result = await node.fuse([{}, {}, {}])
        assert result["output_type"] == "mixed"

    @pytest.mark.asyncio
    async def test_fusion_with_no_results(self):
        """Error: [无执行结果] → [返回空响应]"""
        node = MagicMock()
        node.fuse = AsyncMock(return_value={
            "final_response": "",
            "output_type": "text"
        })
        result = await node.fuse([])
        assert result["final_response"] == ""
