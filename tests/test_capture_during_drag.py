"""Exercise the capture/drag ordering through the registered MCP tools."""

import asyncio
import ctypes
import json
import threading
from contextlib import nullcontext
from types import SimpleNamespace

import pytest
from fastmcp import Client, FastMCP
from PIL import Image

from windows_mcp.desktop import control, service
from windows_mcp.tools import input as input_tools
from windows_mcp.tools import snapshot
from windows_mcp.tools.control_notifications import ControlToolGate


@pytest.mark.parametrize(
    ("policy", "concurrent", "takeover"),
    [
        ("balanced", True, False),
        ("relaxed", True, False),
        ("strict", True, False),
        ("balanced", False, False),
        ("balanced", True, True),
    ],
)
async def test_screenshot_waits_for_drag_release(
    monkeypatch: pytest.MonkeyPatch, policy: str, concurrent: bool, takeover: bool
) -> None:
    owner = control.ControlCoordinator()
    owner.policy = policy
    with owner._lock:
        owner._set_locked("ready")
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )

    desktop = service.Desktop.__new__(service.Desktop)
    events = []
    pressed = threading.Event()
    screenshot_arrived = threading.Event()
    capture_requested = threading.Event()
    capture_entered = threading.Event()
    allow_drag = threading.Event()

    def press(*args, **kwargs) -> None:
        events.append("down")
        pressed.set()
        assert allow_drag.wait(5)

    def capture(_rect) -> tuple[Image.Image, str]:
        events.append("capture")
        capture_entered.set()
        assert not owner._suppress
        return Image.new("RGB", (1, 1)), "synthetic"

    def remember(context) -> None:
        if context.message.name == "Screenshot":
            screenshot_arrived.set()

    def capture_state(instance, **kwargs) -> dict:
        capture_requested.set()
        assert instance.get_screenshot().size == (1, 1)
        return {}

    monkeypatch.setattr(service, "get_controller", lambda: owner)
    monkeypatch.setattr(desktop, "_validate_screen_point", lambda *_: None)
    monkeypatch.setattr(service, "sleep", lambda *_: None)
    monkeypatch.setattr(service.uia, "PressMouse", press)
    monkeypatch.setattr(service.uia, "ReleaseMouse", lambda **_: events.append("up"))
    monkeypatch.setattr(service.uia, "SetCursorPos", lambda *_: events.append("move"))
    monkeypatch.setattr(service.control_overlay, "suspend_for_capture", nullcontext)
    monkeypatch.setattr(service.flash_overlay, "cancel_active_flash", lambda: True)
    monkeypatch.setattr(service.flash_overlay, "show_capture_flash", lambda *_: None)
    monkeypatch.setattr(service.screenshot_capture, "capture", capture)
    monkeypatch.setattr(snapshot, "capture_desktop_state", capture_state)
    monkeypatch.setattr(snapshot, "build_snapshot_response", lambda *_, **__: ["captured"])

    server = FastMCP("capture-during-drag")
    server.add_middleware(ControlToolGate(owner, SimpleNamespace(remember=remember)))
    input_tools.register(server, get_desktop=lambda: desktop, get_analytics=lambda: None)
    snapshot.register(server, get_desktop=lambda: desktop, get_analytics=lambda: None)

    async with Client(server) as client:
        drag_task = asyncio.create_task(
            client.call_tool(
                "Move",
                {"drag": True, "loc": [10, 10], "from_loc": [5, 5], "duration": 0},
                raise_on_error=False,
            )
        )
        screenshot_task = None
        try:
            assert await asyncio.to_thread(pressed.wait, 5)
            if concurrent:
                screenshot_task = asyncio.create_task(client.call_tool("Screenshot"))
                assert await asyncio.to_thread(screenshot_arrived.wait, 5)
                if policy == "strict":
                    assert not capture_requested.is_set()
                else:
                    assert await asyncio.to_thread(capture_requested.wait, 5)
                    assert not await asyncio.to_thread(capture_entered.wait, 0.25)
                assert owner._suppress
            if takeover:
                # Exercise the real hook callback with simulated physical key data.
                # The chord releases suppression without waiting on the input ledger.
                monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *_: 0)
                for vk in (0x11, 0x12, 0x10, 0x08):
                    key = control._KeyHookData()
                    key.vkCode = vk
                    owner._physical_key(0, 0x100, ctypes.addressof(key))
                assert owner._fast_takeover and not owner._suppress
            allow_drag.set()
            drag_result = await asyncio.wait_for(drag_task, 5)
            if screenshot_task is None:
                screenshot_task = asyncio.create_task(client.call_tool("Screenshot"))
            screenshot_result = await asyncio.wait_for(screenshot_task, 5)
        finally:
            allow_drag.set()
            await asyncio.gather(
                *(task for task in (drag_task, screenshot_task) if task is not None),
                return_exceptions=True,
            )

    assert json.loads(screenshot_result.content[0].text) == ["captured"]
    assert owner.input_ledger.pending() == ()
    if takeover:
        assert drag_result.is_error
        assert "CONTROL_PREEMPTED" in drag_result.content[0].text
        assert owner.status()["state"] == "user" and not owner._suppress
        assert events == ["down", "up", "capture"]
    else:
        assert not drag_result.is_error
        assert "Dragged from (5,5) to (10,10)" in drag_result.content[0].text
        assert owner._suppress
        assert events == ["down", "move", "up", "capture"]
