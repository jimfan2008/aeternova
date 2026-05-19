import pytest
from agent_runtime.adapter.openclaw_adapter import OpenClawAdapter


class TestOpenClawAdapter:
    @pytest.mark.asyncio
    async def test_initial_defaults(self):
        adapter = OpenClawAdapter("oc-test", name="OCAgent")
        assert adapter.agent_type == "openclaw"
        assert adapter.agent_id == "oc-test"
        assert adapter.name == "OCAgent"

    @pytest.mark.asyncio
    async def test_default_capabilities(self):
        adapter = OpenClawAdapter("oc-test")
        caps = await adapter.get_capabilities()
        names = [c.name for c in caps]
        assert "代码执行" in names
        assert "文件操作" in names
        assert "网络访问" in names
        assert "浏览器自动化" in names
