"""Unit tests for the Registry list character cap, without a Windows registry."""

from windows_mcp import registry
from windows_mcp.registry import service
from windows_mcp.registry.views import DEFAULT_LIST_MAX_OUTPUT


def test_cap_list_output_passes_through_under_the_limit():
    assert service.cap_list_output("short answer", 1000) == "short answer"


def test_cap_list_output_is_disabled_by_zero_or_negative():
    text = "x" * 500
    assert service.cap_list_output(text, 0) == text
    assert service.cap_list_output(text, -1) == text


def test_cap_list_output_keeps_head_and_tail_and_names_max_output():
    text = "HEAD" + "x" * 5000 + "TAIL"

    capped = service.cap_list_output(text, 1000)

    assert len(capped) <= 1000
    assert capped.startswith("HEAD")
    assert capped.endswith("TAIL")
    assert "...[Output truncated:" in capped
    assert "max_output" in capped
    assert "0 disables" in capped


def test_cap_list_output_uses_a_short_marker_for_tiny_limits():
    text = "hello world"
    capped = service.cap_list_output(text, 5)
    assert capped == "h...d"
    assert len(capped) <= 5


def test_list_key_caps_a_large_answer_at_the_default_limit(monkeypatch):
    body = "Values:\n" + "\n".join(
        f"v{index:04d} (String) : {'x' * 60}" for index in range(1000)
    )
    monkeypatch.setattr(
        service.PowerShellExecutor,
        "execute_command",
        staticmethod(lambda *args, **kwargs: (body, 0)),
    )

    result = registry.list_key("HKCU:\\Software\\Big")

    assert len(result) <= DEFAULT_LIST_MAX_OUTPUT
    assert "...[Output truncated:" in result
    assert "max_output" in result


def test_list_key_max_output_zero_returns_everything(monkeypatch):
    body = "Values:\n" + "\n".join(
        f"v{index:04d} (String) : {'x' * 60}" for index in range(100)
    )
    monkeypatch.setattr(
        service.PowerShellExecutor,
        "execute_command",
        staticmethod(lambda *args, **kwargs: (body, 0)),
    )

    result = registry.list_key("HKCU:\\Software\\Big", max_output=0)

    assert result == f"Registry key [HKCU:\\Software\\Big]:\n{body}"
    assert "Output truncated" not in result
