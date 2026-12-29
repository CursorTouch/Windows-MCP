"""Policy behavior at the MCP boundary, without hooks or physical input."""

import asyncio
import json
import threading
import time
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastmcp import Client, FastMCP
from PIL import Image

from windows_mcp.desktop import service
from windows_mcp.desktop.control import ControlCoordinator
from windows_mcp.tools import input as input_tools
from windows_mcp.tools import multi as multi_tools
from windows_mcp.tools import register_all, snapshot
from windows_mcp.tools.control_notifications import ControlNotifier, ControlToolGate
from windows_mcp.tools.control_policy import CLASSIFIED_TOOLS, MODES, requires_control


@pytest.mark.parametrize("policy", ["relaxed", "balanced", "strict"])
@pytest.mark.parametrize(
    "name,args,category",
    [
        (name, {}, "direct")
        for name in ("Click", "Type", "Scroll", "Move", "Shortcut", "MultiSelect", "MultiEdit")
    ]
    + [(name, {}, "possible") for name in ("PowerShell", "Notification")]
    + [
        (name, {}, "other")
        for name in (
            "FileSystem",
            "Registry",
            "Snapshot",
            "Screenshot",
            "Scrape",
            "Wait",
            "WaitFor",
            "DisplayInventory",
        )
    ]
    + [
        ("App", {}, "possible"),
        ("App", {"mode": "launch"}, "possible"),
        ("App", {"mode": "launch_executable"}, "possible"),
        ("App", {"mode": "switch"}, "direct"),
        ("App", {"mode": "resize"}, "direct"),
    ]
    + [
        ("Process", {"mode": "list"}, "other"),
        ("Process", {"mode": "kill"}, "possible"),
        ("Clipboard", {"mode": "get"}, "other"),
        ("Clipboard", {"mode": "set"}, "possible"),
    ],
)
def test_operation_matrix(policy, name, args, category):
    expected = (
        category == "direct"
        or policy == "strict"
        or (policy == "balanced" and category == "possible")
    )
    assert requires_control(policy, name, args) is expected


@pytest.mark.parametrize("policy", ["relaxed", "balanced", "strict"])
def test_unknown_and_status(policy):
    assert requires_control(policy, "NewTool")
    for tool in MODES:
        for mode in ("new-mode", None, [], {}):
            assert requires_control(policy, tool, {"mode": mode})
    assert not requires_control(policy, "ControlStatus")


@pytest.mark.asyncio
async def test_registration_and_mode_coverage():
    mcp = FastMCP("policy-coverage")
    register_all(mcp, get_desktop=lambda: None, get_analytics=lambda: None)
    async with Client(mcp) as client:
        tools = await client.list_tools()
    assert {tool.name for tool in tools} == CLASSIFIED_TOOLS
    for tool in tools:
        if tool.name in MODES:
            schema = tool.input_schema if hasattr(tool, "input_schema") else tool.inputSchema
            assert set(schema["properties"]["mode"]["enum"]) == set(MODES[tool.name])


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["user", "unavailable"])
@pytest.mark.parametrize("policy", ["relaxed", "balanced", "strict"])
async def test_live_mcp_gate_decisions(policy, state):
    owner = ControlCoordinator()
    owner.policy = policy
    owner._state = state
    owner._last_user = time.monotonic()
    mcp = FastMCP("policy-gate")
    mcp.add_middleware(ControlToolGate(owner, ControlNotifier(owner)))
    effects = []
    for name in ("PowerShell", "Wait", "Click", "Clipboard"):

        def probe(mode: str = "get", _name=name):
            effects.append(_name)
            return "executed"

        mcp.tool(name=name)(probe)
    async with Client(mcp) as client:
        for name, arguments, expected in (
            ("PowerShell", {}, policy != "relaxed"),
            ("Wait", {}, policy == "strict"),
            ("Click", {}, True),
            ("Clipboard", {"mode": "get"}, policy == "strict"),
            ("Clipboard", {"mode": "set"}, policy != "relaxed"),
        ):
            count = len(effects)
            result = await client.call_tool(name, arguments, raise_on_error=False)
            assert result.is_error is expected
            assert len(effects) == count + (not expected)


def context(name):
    return SimpleNamespace(message=SimpleNamespace(name=name, arguments={}))


@pytest.mark.asyncio
@pytest.mark.parametrize("ending", ["success", "error", "cancel"])
async def test_background_does_not_take_lock_or_lease(ending):
    owner = ControlCoordinator()  # Default policy is A; no hooks installed.
    owner.begin_call = Mock(side_effect=AssertionError("background acquired lease"))
    owner.end_call = Mock(side_effect=AssertionError("background extended lease"))
    gate = ControlToolGate(owner, SimpleNamespace(remember=lambda _: None))
    entered, release = asyncio.Event(), asyncio.Event()

    async def background(_):
        entered.set()
        await release.wait()
        if ending == "error":
            raise RuntimeError("background failed")
        return "done"

    # A held desktop lock must not delay this background request.
    await gate._call_lock.acquire()
    task = asyncio.create_task(gate.on_call_tool(context("PowerShell"), background))
    try:
        await asyncio.wait_for(entered.wait(), 2)
        result = await asyncio.wait_for(
            gate.on_call_tool(context("Wait"), lambda _: asyncio.sleep(0, result="query")), 2
        )
        assert result == "query"
        gate._call_lock.release()
        # The long-running background operation must not hold the lock either.
        await asyncio.wait_for(gate._call_lock.acquire(), 2)
        gate._call_lock.release()
        if ending == "cancel":
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        else:
            release.set()
            if ending == "error":
                with pytest.raises(RuntimeError, match="background failed"):
                    await task
            else:
                assert await task == "done"
        owner.begin_call.assert_not_called()
        owner.end_call.assert_not_called()
    finally:
        release.set()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        if gate._call_lock.locked():
            gate._call_lock.release()


@pytest.mark.asyncio
async def test_protected_call_can_run_while_background_is_running():
    owner = ControlCoordinator()
    owner.status = Mock(return_value={"state": "ready"})
    owner.begin_call = Mock(return_value=7)
    owner.checkpoint = Mock()
    owner.end_call = Mock()
    gate = ControlToolGate(owner, SimpleNamespace(remember=lambda _: None))
    entered, release = asyncio.Event(), asyncio.Event()

    async def background(_):
        entered.set()
        await release.wait()

    task = asyncio.create_task(gate.on_call_tool(context("PowerShell"), background))
    try:
        await asyncio.wait_for(entered.wait(), 2)
        assert (
            await asyncio.wait_for(
                gate.on_call_tool(context("Click"), lambda _: asyncio.sleep(0, result="clicked")), 2
            )
            == "clicked"
        )
        owner.begin_call.assert_called_once_with("Click")
        owner.end_call.assert_called_once_with(7)
        assert not task.done()
    finally:
        release.set()
        await asyncio.wait_for(task, 2)


@pytest.mark.asyncio
@pytest.mark.parametrize("tool_name", ["Screenshot", "Snapshot"])
@pytest.mark.parametrize(
    "running_tool,running_args",
    [
        ("PowerShell", {}),
        ("Notification", {}),
        ("App", {"mode": "launch"}),
    ],
)
async def test_capture_tools_do_not_wait_for_balanced_possible_tools(
    tool_name, running_tool, running_args
):
    owner = ControlCoordinator()
    owner.policy = "balanced"
    owner.status = Mock(return_value={"state": "ready"})
    owner.begin_call = Mock(return_value=7)
    owner.checkpoint = Mock()
    owner.end_call = Mock()
    gate = ControlToolGate(owner, SimpleNamespace(remember=lambda _: None))
    entered, release = asyncio.Event(), asyncio.Event()

    async def long_call(_):
        entered.set()
        await release.wait()
        return "finished"

    running_ctx = SimpleNamespace(
        message=SimpleNamespace(name=running_tool, arguments=running_args)
    )
    task = asyncio.create_task(gate.on_call_tool(running_ctx, long_call))
    try:
        await asyncio.wait_for(entered.wait(), 2)
        assert gate._call_lock.locked()
        # A screenshot/snapshot used to watch a long balanced-policy tool must not wait on _call_lock.
        result = await asyncio.wait_for(
            gate.on_call_tool(context(tool_name), lambda _: asyncio.sleep(0, result="captured")), 2
        )
        assert result == "captured"
        assert not task.done()
        owner.begin_call.assert_called_once_with(running_tool)
    finally:
        release.set()
        await asyncio.wait_for(task, 2)
    owner.end_call.assert_called_once_with(7)
    assert not gate._call_lock.locked()


@pytest.mark.asyncio
@pytest.mark.parametrize("tool_name", ["Screenshot", "Snapshot"])
async def test_capture_tools_still_run_in_user_state_under_relaxed_policy(tool_name):
    owner = ControlCoordinator()
    owner.policy = "relaxed"
    owner._state = "user"
    owner._last_user = time.monotonic()
    gate = ControlToolGate(owner, SimpleNamespace(remember=lambda _: None))
    result = await asyncio.wait_for(
        gate.on_call_tool(context(tool_name), lambda _: asyncio.sleep(0, result="ok")), 2
    )
    assert result == "ok"
    assert not gate._call_lock.locked()


@pytest.mark.asyncio
@pytest.mark.parametrize("policy", ["relaxed", "balanced"])
@pytest.mark.parametrize(
    ("tool_name", "arguments"),
    [
        ("Type", {"loc": [10, 10], "text": "ab"}),
        ("Click", {"loc": [10, 10], "clicks": 2}),
        ("Move", {"loc": [100, 10]}),
        ("Scroll", {"type": "vertical", "direction": "down", "wheel_times": 2}),
        ("MultiSelect", {"press_ctrl": False, "locs": [[10, 10], [20, 20]]}),
    ],
)
async def test_screenshot_does_not_preempt_concurrent_input_tools(
    monkeypatch, policy, tool_name, arguments
):
    owner = ControlCoordinator()
    owner.policy = policy
    with owner._lock:
        owner._set_locked("ready")
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )

    desktop = service.Desktop.__new__(service.Desktop)
    step1_entered = threading.Event()
    step1_exited = threading.Event()
    capture_paused = threading.Event()
    release_capture = threading.Event()
    steps = 0

    def on_input_step(*args, **kwargs):
        nonlocal steps
        steps += 1
        if steps == 1:
            step1_entered.set()
            assert capture_paused.wait(5)
            step1_exited.set()

    def capture(_rect):
        assert owner._visual_paused and not owner._suppress
        capture_paused.set()
        assert release_capture.wait(5)
        return Image.new("RGB", (1, 1)), "synthetic"

    def capture_state(instance, **kwargs):
        assert instance.get_screenshot().size == (1, 1)
        return {}

    monkeypatch.setattr(service, "get_controller", lambda: owner)
    monkeypatch.setattr(desktop, "_validate_screen_point", lambda *_: None)
    monkeypatch.setattr(desktop, "_refuse_if_blocked", lambda *_, **__: None)
    monkeypatch.setattr(desktop, "_modal_dialog_warning", lambda *_: "")
    monkeypatch.setattr(desktop, "_read_back", lambda *_, **__: ("", True))
    monkeypatch.setattr(service, "sleep", lambda *_: None)
    monkeypatch.setattr(service.control_overlay, "ripple", lambda *_: None)
    monkeypatch.setattr(service.control_overlay, "suspend_for_capture", nullcontext)
    monkeypatch.setattr(service.flash_overlay, "cancel_active_flash", lambda: True)
    monkeypatch.setattr(service.flash_overlay, "show_capture_flash", lambda *_: None)
    monkeypatch.setattr(service.screenshot_capture, "capture", capture)
    monkeypatch.setattr(snapshot, "capture_desktop_state", capture_state)
    monkeypatch.setattr(snapshot, "build_snapshot_response", lambda *_, **__: ["captured"])
    monkeypatch.setattr(service.uia, "GetDoubleClickTime", lambda: 500)
    monkeypatch.setattr(service.uia, "GetCursorPos", lambda: (0, 10))
    monkeypatch.setattr(
        service.uia,
        "Click",
        on_input_step if tool_name in ("Click", "MultiSelect") else lambda *_, **__: None,
    )
    monkeypatch.setattr(service.uia, "SendKeys", on_input_step)
    monkeypatch.setattr(service.uia, "SetCursorPos", on_input_step)
    monkeypatch.setattr(service.uia, "WheelDown", on_input_step)

    server = FastMCP("capture-during-input")
    server.add_middleware(ControlToolGate(owner, SimpleNamespace(remember=lambda _: None)))
    input_tools.register(server, get_desktop=lambda: desktop, get_analytics=lambda: None)
    multi_tools.register(server, get_desktop=lambda: desktop, get_analytics=lambda: None)
    snapshot.register(server, get_desktop=lambda: desktop, get_analytics=lambda: None)

    async with Client(server) as client:
        input_task = asyncio.create_task(
            client.call_tool(tool_name, arguments, raise_on_error=False)
        )
        screenshot_task = None
        try:
            assert await asyncio.to_thread(step1_entered.wait, 5)
            screenshot_task = asyncio.create_task(client.call_tool("Screenshot"))
            assert await asyncio.to_thread(step1_exited.wait, 5)
            # Let the input tool reach its next checkpoint while capture holds _visual_paused.
            await asyncio.sleep(0.05)
            assert steps == 1
            release_capture.set()
            screenshot_result = await asyncio.wait_for(screenshot_task, 5)
            input_result = await asyncio.wait_for(input_task, 5)
        finally:
            capture_paused.set()
            release_capture.set()
            await asyncio.gather(
                *(task for task in (input_task, screenshot_task) if task is not None),
                return_exceptions=True,
            )

    assert not input_result.is_error
    assert json.loads(screenshot_result.content[0].text) == ["captured"]
    assert steps >= 2
    assert owner._suppress


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel", [False, True])
async def test_gate_checkpoint_capture_wait_does_not_block_event_loop(cancel):
    owner = ControlCoordinator()
    owner.policy = "relaxed"
    with owner._lock:
        owner._set_locked("ready")
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )

    capture_gen: list[int | None] = []
    checkpoint_entered = threading.Event()
    real_begin = owner.begin_call
    real_checkpoint = owner.checkpoint

    def begin_then_pause(name: str) -> int:
        token = real_begin(name)
        capture_gen.append(owner.pause_for_capture())
        return token

    def tracked_checkpoint(token: int) -> None:
        checkpoint_entered.set()
        real_checkpoint(token)

    owner.begin_call = begin_then_pause
    owner.checkpoint = tracked_checkpoint

    gate = ControlToolGate(owner, SimpleNamespace(remember=lambda _: None))
    call_task = asyncio.create_task(
        gate.on_call_tool(context("Click"), lambda _: asyncio.sleep(0, result="clicked"))
    )
    try:
        assert await asyncio.to_thread(checkpoint_entered.wait, 2)
        # While checkpoint() waits on _visual_paused off-loop, ControlStatus still runs promptly.
        status_result = await asyncio.wait_for(
            gate.on_call_tool(context("ControlStatus"), lambda _: asyncio.sleep(0, result="ok")),
            1,
        )
        assert status_result == "ok"
        assert not call_task.done()
        if cancel:
            call_task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await asyncio.wait_for(call_task, 1)
            assert not gate._call_lock.locked()
        else:
            owner.resume_after_capture(capture_gen[0], restored=True)
            assert await asyncio.wait_for(call_task, 1) == "clicked"
            assert not gate._call_lock.locked()
    finally:
        if capture_gen:
            owner.resume_after_capture(capture_gen[0], restored=True)
        call_task.cancel()
        await asyncio.gather(call_task, return_exceptions=True)
