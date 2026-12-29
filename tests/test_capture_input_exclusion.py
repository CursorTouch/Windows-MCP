"""Exercise capture contention without a real Windows desktop."""

import asyncio
import base64
from contextlib import nullcontext
from io import BytesIO
from threading import Event
from unittest.mock import Mock

import pytest
from fastmcp import Client, FastMCP
from PIL import Image

from windows_mcp.desktop import control, service
from windows_mcp.desktop.control_context import current_request_closed, current_token
from windows_mcp.infrastructure import run_uia_affine
from windows_mcp.tools import snapshot
from windows_mcp.tree.views import BoundingBox


@pytest.fixture
def desktop_and_owner(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[service.Desktop, control.ControlCoordinator]:
    owner = control.ControlCoordinator()
    with owner._lock:
        owner._set_locked("ready")
    owner.input_ledger.enable()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    desktop = service.Desktop.__new__(service.Desktop)
    monkeypatch.setattr(service, "get_controller", lambda: owner)
    monkeypatch.setattr(desktop, "_validate_screen_point", lambda *_: None)
    monkeypatch.setattr(service, "sleep", lambda *_: None)
    monkeypatch.setattr(service.uia, "PressMouse", Mock())
    monkeypatch.setattr(service.uia, "ReleaseMouse", Mock())
    monkeypatch.setattr(service.uia, "SetCursorPos", Mock())
    monkeypatch.setattr(service.control_overlay, "suspend_for_capture", nullcontext)
    monkeypatch.setattr(service.flash_overlay, "cancel_active_flash", lambda: True)
    monkeypatch.setattr(service.flash_overlay, "show_capture_flash", Mock())
    monkeypatch.setattr(
        service.screenshot_capture, "capture", lambda _: (Image.new("RGB", (120, 120)), "test")
    )
    return desktop, owner


@pytest.mark.parametrize("action", ["left", "right", "select"])
async def test_capture_waits_until_modifier_is_released(monkeypatch, desktop_and_owner, action):
    desktop, owner = desktop_and_owner
    held, release, requested, captured = Event(), Event(), Event(), Event()
    events = []

    def input_step(*args, **kwargs):
        events.append("input")
        held.set()
        assert release.wait(5)

    def capture(_):
        events.append("capture")
        captured.set()
        return Image.new("RGB", (120, 120)), "test"

    def take_screenshot():
        requested.set()
        return desktop.get_screenshot()

    monkeypatch.setattr(service.uia, "PressKey", lambda *_, **__: events.append("down"))
    monkeypatch.setattr(service.uia, "ReleaseKey", lambda *_, **__: events.append("up"))
    monkeypatch.setattr(service.uia, "WheelUp", input_step)
    monkeypatch.setattr(service.uia, "WheelDown", input_step)
    monkeypatch.setattr(service.uia, "Click", input_step)
    monkeypatch.setattr(service.screenshot_capture, "capture", capture)

    def hold_modifier():
        token = owner.begin_call("MultiSelect" if action == "select" else "Scroll")
        marker = current_token.set(token)
        try:
            if action == "select":
                desktop.multi_select(press_ctrl=True, locs=[(40, 40)])
            else:
                desktop.scroll(None, "horizontal", action)
        finally:
            current_token.reset(marker)
            owner.end_call(token)

    input_task = asyncio.create_task(run_uia_affine(hold_modifier))
    capture_task = None
    try:
        assert await asyncio.to_thread(held.wait, 5)
        capture_task = asyncio.create_task(asyncio.to_thread(take_screenshot))
        assert await asyncio.to_thread(requested.wait, 5)
        assert not await asyncio.to_thread(captured.wait, 0.25)
        assert owner._suppress
        release.set()
        await asyncio.wait_for(input_task, 5)
        await asyncio.wait_for(capture_task, 5)
    finally:
        release.set()
        await asyncio.gather(
            *(task for task in (input_task, capture_task) if task is not None),
            return_exceptions=True,
        )

    assert events == ["down", "input", "up", "capture"]
    assert owner.input_ledger.pending() == ()
    token = owner.begin_call("Move")
    try:
        owner.checkpoint(token)
    finally:
        owner.end_call(token)


@pytest.mark.parametrize("cancel", [False, True])
async def test_stalled_capture_does_not_pin_uia_worker(monkeypatch, desktop_and_owner, cancel):
    desktop, _ = desktop_and_owner
    entered, release, drag_started, closed = Event(), Event(), Event(), Event()

    def capture(_):
        entered.set()
        assert release.wait(5)
        return Image.new("RGB", (120, 120)), "test"

    def drag():
        marker = current_request_closed.set(closed)
        try:
            desktop.drag((60, 60), from_loc=(20, 20), duration=0)
        finally:
            current_request_closed.reset(marker)

    monkeypatch.setattr(service.screenshot_capture, "capture", capture)
    monkeypatch.setattr(service, "sleep", lambda _: drag_started.set())
    # Keep the cancellation case distinct from the ordinary acquisition deadline.
    monkeypatch.setattr(service, "_HELD_INPUT_WAIT_SECONDS", 2 if cancel else 0.15, raising=False)
    capture_task = asyncio.create_task(asyncio.to_thread(desktop.get_screenshot))
    drag_task = None
    try:
        assert await asyncio.to_thread(entered.wait, 5)
        drag_task = asyncio.create_task(run_uia_affine(drag))
        assert await asyncio.to_thread(drag_started.wait, 5)
        if cancel:
            closed.set()
        with pytest.raises(control.ControlBlocked, match="CONTROL_PREEMPTED"):
            await asyncio.wait_for(asyncio.shield(drag_task), 1)
        service.uia.PressMouse.assert_not_called()
        assert await asyncio.wait_for(run_uia_affine(lambda: True), 1)
    finally:
        release.set()
        await asyncio.gather(
            *(task for task in (capture_task, drag_task) if task is not None),
            return_exceptions=True,
        )


async def test_cancelled_capture_waiter_does_not_capture_or_flash(monkeypatch, desktop_and_owner):
    desktop, _ = desktop_and_owner
    step_started, release, requested, closed = Event(), Event(), Event(), Event()

    def move(*_):
        step_started.set()
        assert release.wait(5)

    def take_screenshot():
        marker = current_request_closed.set(closed)
        try:
            requested.set()
            desktop.get_screenshot()
        finally:
            current_request_closed.reset(marker)

    backend = Mock(return_value=(Image.new("RGB", (120, 120)), "test"))
    monkeypatch.setattr(service.uia, "SetCursorPos", move)
    monkeypatch.setattr(service.screenshot_capture, "capture", backend)
    drag = asyncio.create_task(run_uia_affine(desktop.drag, (90, 90), (20, 20), 0))
    capture = None
    try:
        assert await asyncio.to_thread(step_started.wait, 5)
        capture = asyncio.create_task(asyncio.to_thread(take_screenshot))
        assert await asyncio.to_thread(requested.wait, 5)
        closed.set()
        release.set()
        await asyncio.wait_for(drag, 5)
        with pytest.raises(control.ControlBlocked, match="CONTROL_PREEMPTED"):
            await asyncio.wait_for(capture, 5)
    finally:
        release.set()
        await asyncio.gather(
            *(task for task in (drag, capture) if task is not None), return_exceptions=True
        )
    backend.assert_not_called()
    service.flash_overlay.show_capture_flash.assert_not_called()


@pytest.mark.parametrize("annotated", [False, True])
async def test_screenshot_reports_cursor_after_drag(monkeypatch, desktop_and_owner, annotated):
    desktop, _ = desktop_and_owner
    step_started, release, queried, sampled = Event(), Event(), Event(), Event()
    start, end = (20, 20), (90, 90)
    position = start

    def move(x, y):
        nonlocal position
        step_started.set()
        assert release.wait(5)
        position = (x, y)

    def get_cursor():
        sampled.set()
        return position

    def get_desktops():
        queried.set()
        return [{"id": "1", "name": "Desktop 1"}]

    desktop.tree = Mock(
        screen_box=BoundingBox(left=0, top=0, right=120, bottom=120, width=120, height=120)
    )
    monkeypatch.setattr(desktop, "get_displays", lambda: [])
    monkeypatch.setattr(desktop, "get_cursor_location", get_cursor)
    monkeypatch.setattr(service, "get_current_desktop", lambda: {"id": "1", "name": "Desktop 1"})
    monkeypatch.setattr(service, "get_all_desktops", get_desktops)
    monkeypatch.setattr(service.uia, "GetVirtualScreenRect", lambda: (0, 0, 120, 120))
    monkeypatch.setattr(service.uia, "SetCursorPos", move)
    server = FastMCP("capture-cursor")
    snapshot.register(server, get_desktop=lambda: desktop, get_analytics=lambda: None)

    async with Client(server) as client:
        drag = asyncio.create_task(run_uia_affine(desktop.drag, end, start, 0))
        capture = None
        try:
            assert await asyncio.to_thread(step_started.wait, 5)
            capture = asyncio.create_task(
                client.call_tool("Screenshot", {"use_annotation": annotated})
            )
            assert await asyncio.to_thread(queried.wait, 5)
            # On v1 this observes an early sample while the cursor is still at start.
            await asyncio.to_thread(sampled.wait, 0.25)
            release.set()
            await asyncio.wait_for(drag, 5)
            result = await asyncio.wait_for(capture, 5)
        finally:
            release.set()
            await asyncio.gather(
                *(task for task in (drag, capture) if task is not None), return_exceptions=True
            )

    assert "Cursor Position: (90, 90)" in result.content[0].text
    if annotated:
        image = Image.open(BytesIO(base64.b64decode(result.content[1].data)))
        assert image.getpixel(end) == (255, 0, 0)
        assert image.getpixel(start) == (0, 0, 0)
