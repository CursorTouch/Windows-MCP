"""Exercise Wait through the registered MCP tool schema without sleeping."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastmcp import Client, FastMCP

from windows_mcp.tools import input as input_tools


@pytest.fixture
def wait_tool(monkeypatch: pytest.MonkeyPatch) -> tuple[FastMCP, Mock]:
    sleep = Mock()
    monkeypatch.setattr(input_tools, "time", SimpleNamespace(sleep=sleep))
    server = FastMCP("wait-test")
    input_tools.register(server, get_desktop=lambda: None, get_analytics=lambda: None)
    return server, sleep


@pytest.mark.parametrize(
    ("duration", "expected"),
    [(0.5, "0.5"), (0, "0"), (2, "2")],
)
async def test_wait_accepts_fractional_and_whole_seconds(
    wait_tool: tuple[FastMCP, Mock], duration: float, expected: str
) -> None:
    server, sleep = wait_tool
    async with Client(server) as client:
        result = await client.call_tool("Wait", {"duration": duration}, raise_on_error=False)

    assert not result.is_error, result.content
    sleep.assert_called_once_with(duration)
    assert result.content[0].text == f"Waited for {expected} seconds."


@pytest.mark.parametrize("duration", [-0.5, "NaN", "Infinity"])
async def test_wait_rejects_invalid_duration_before_sleep(
    wait_tool: tuple[FastMCP, Mock], duration: float | str
) -> None:
    server, sleep = wait_tool
    async with Client(server) as client:
        result = await client.call_tool("Wait", {"duration": duration}, raise_on_error=False)

    assert result.is_error
    sleep.assert_not_called()
