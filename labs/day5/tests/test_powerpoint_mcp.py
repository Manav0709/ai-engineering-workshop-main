"""MCP exposure tests: role is process-bound and only read tools are discoverable."""
from __future__ import annotations

import asyncio
import pytest

pytest.importorskip("mcp")
from mcp import Client

from labs.day5.options.powerpoint_agent.mcp_server import make_server


def test_powerpoint_mcp_tools_are_read_only_and_role_bound():
    async def exercise():
        async with Client(make_server("staff")) as client:
            listed = await client.list_tools()
            tools = {tool.name: tool for tool in listed.tools}
            assert set(tools) == {"get_template", "search_inputs"}
            assert all(tool.annotations and tool.annotations.read_only_hint for tool in tools.values())
            assert "role" not in tools["search_inputs"].input_schema["properties"]
            assert "publish_deck" not in tools

            restricted = await client.call_tool("search_inputs", {
                "query": "gross margin shrinkage EBITDA", "k": 100,
            })
            assert not restricted.is_error
            rendered = " ".join(item.text for item in (restricted.content or []) if getattr(item, "text", None))
            assert "margin-detail" not in rendered

            template = await client.call_tool("get_template", {})
            assert not template.is_error

    asyncio.run(exercise())


def test_powerpoint_mcp_requires_a_bound_role():
    from labs.day5.options.powerpoint_agent.mcp_server import make_server

    with pytest.raises(ValueError, match="trusted process role"):
        make_server(" ")
