"""The PC stays awake while tools are in use, and sleeps as usual when no call comes in (#408)."""

import asyncio
import contextvars
import gc
import weakref
from unittest.mock import Mock

import pytest
from fastmcp import Client, FastMCP

from windows_mcp import __main__ as cli
from windows_mcp.desktop import control, service
from windows_mcp.infrastructure import power
from windows_mcp.infrastructure.config import ControlConfig
from windows_mcp.infrastructure.power import KeepAwake, keep_awake_enabled
from windows_mcp.tools.control_notifications import ControlToolGate

DISPLAY, SYSTEM = 0, 1  # POWER_REQUEST_TYPE


class FakePC:
    """Stands in for kernel32: a PC with Windows 11 that sleeps after 5 minutes without input.

    A request only holds that off. The timer goes on underneath, and if it has run out when the
    last request ends, the PC sleeps at once.
    """

    def __init__(self) -> None:
        self.requests = {}  # What each open request asks for.
        self.created = 0
        self.without_effect = set()
        self.minutes = 0
        self.last_input = 0
        self.asleep = False

    @property
    def kept_on(self) -> set[int]:
        working = self.requests.keys() - self.without_effect
        return set().union(*(self.requests[request] for request in working))

    async def wait(self, minutes: int) -> None:
        self.minutes += minutes
        for _ in range(2):  # In the first round, the timers that are due run after this task.
            await asyncio.sleep(0)
        self.sleep_if_idle()

    def sleep_if_idle(self) -> None:
        if self.minutes - self.last_input >= 5 and SYSTEM not in self.kept_on:
            self.asleep = True

    def sleep_by_hand(self) -> None:
        """Somebody chooses Sleep, which ends all requests, and later wakes the PC with a key."""
        self.without_effect.update(self.requests)
        self.minutes += 1
        self.last_input = self.minutes

    def PowerCreateRequest(self, _reason) -> int:
        self.created += 1
        self.requests[self.created] = set()
        return self.created

    def PowerSetRequest(self, request: int, kind: int) -> int:
        self.requests[request].add(kind)
        return 1

    def PowerClearRequest(self, request: int, kind: int) -> int:
        self.requests[request].remove(kind)
        self.sleep_if_idle()
        return 1

    def CloseHandle(self, request: int) -> int:
        assert not self.requests.pop(request)
        return 1


@pytest.fixture
async def pc(monkeypatch):
    pc = FakePC()
    monkeypatch.setattr(power, "_kernel32", pc)
    # The same time passes for the event loop, which ends a request some time after its call.
    loop = asyncio.get_running_loop()
    clock = loop.time
    monkeypatch.setattr(loop, "time", lambda: clock() + pc.minutes * 60)
    return pc


@pytest.fixture
def server(pc):
    server = FastMCP("test")
    server.add_middleware(KeepAwake())

    @server.tool
    async def work(minutes: int) -> list[int]:
        await pc.wait(minutes)
        return sorted(pc.kept_on)

    @server.tool
    def fail() -> None:
        assert pc.kept_on == {DISPLAY, SYSTEM}
        raise ValueError("no such file")

    return server


async def start_call(hook: KeepAwake) -> asyncio.Task:
    started = asyncio.Event()

    async def tool(_context):
        started.set()
        await asyncio.Event().wait()

    call = asyncio.create_task(hook.on_call_tool(None, tool))
    await asyncio.wait_for(started.wait(), 1)
    return call


async def cancel(call: asyncio.Task) -> None:
    call.cancel()
    with pytest.raises(asyncio.CancelledError):
        await call


async def test_long_call_keeps_the_pc_awake(pc, server):
    async with Client(server) as client:
        during = await client.call_tool("work", {"minutes": 20})
    assert not pc.asleep
    assert during.data == [DISPLAY, SYSTEM]

    # The display may turn off as usual now, but the PC stays awake for the next call.
    assert pc.kept_on == {SYSTEM}
    await pc.wait(14)
    assert not pc.asleep
    await pc.wait(1)
    assert pc.asleep
    assert not pc.requests


async def test_pauses_between_calls_do_not_matter(pc, server):
    async with Client(server) as client:
        for _ in range(6):
            await client.call_tool("work", {"minutes": 0})
            await pc.wait(14)
        assert not pc.asleep
        assert len(pc.requests) == 1  # Only the one of the last call is left.

        # A client that is only connected doesn't count.
        await client.list_tools()
        await pc.wait(1)
        assert pc.asleep


async def test_failed_call_ends_like_any_other(pc, server):
    async with Client(server) as client:
        result = await client.call_tool("fail", raise_on_error=False)
    assert "no such file" in str(result.content)
    assert pc.kept_on == {SYSTEM}
    await pc.wait(15)
    assert not pc.requests


async def test_calls_that_overlap_or_are_cancelled(pc):
    hook = KeepAwake()
    first, second = await start_call(hook), await start_call(hook)
    await cancel(first)
    await pc.wait(20)
    assert pc.kept_on == {DISPLAY, SYSTEM}
    await cancel(second)
    assert pc.kept_on == {SYSTEM}
    await pc.wait(14)
    assert not pc.asleep
    await pc.wait(1)
    assert pc.asleep


async def test_calls_after_sleep_by_hand_keep_the_pc_awake_again(pc):
    hook = KeepAwake()
    await cancel(await start_call(hook))
    goes_on = await start_call(hook)
    pc.sleep_by_hand()

    await pc.wait(4)
    await cancel(await start_call(hook))
    await pc.wait(14)
    # Now only the time after that call keeps the PC awake, not this one that began before.
    await cancel(goes_on)
    await pc.wait(14)
    long_call = await start_call(hook)
    await pc.wait(20)
    await cancel(long_call)
    await pc.wait(14)
    assert not pc.asleep
    await pc.wait(1)
    assert pc.asleep


async def test_waiting_after_a_call_does_not_keep_it_in_memory(pc):
    # FastMCP keeps the request, with all its arguments, in a variable like this one.
    current = contextvars.ContextVar("current")

    class Request:
        pass

    async def call() -> weakref.ref:
        request = Request()
        current.set(request)
        await KeepAwake().on_call_tool(None, lambda _: asyncio.sleep(0))
        return weakref.ref(request)

    request = await asyncio.create_task(call())
    await pc.wait(1)
    gc.collect()
    assert pc.kept_on == {SYSTEM}
    assert request() is None


async def test_tools_work_when_windows_refuses(monkeypatch, caplog):
    class Refuses:
        def __getattr__(self, name):
            return lambda *args: power._INVALID_HANDLE if name == "PowerCreateRequest" else 0

    monkeypatch.setattr(power, "_kernel32", Refuses())
    power._warn.cache_clear()
    hook = KeepAwake()
    for _ in range(2):
        assert await hook.on_call_tool(None, lambda _: asyncio.sleep(0, "done")) == "done"
    assert caplog.text.count("The PC can go to sleep while a tool runs") == 1


def test_windows_accepts_the_request():
    """The other tests use a fake PC, so try the real functions once."""
    request = power._PowerRequest("A test of Windows-MCP is running", DISPLAY, SYSTEM)._handle
    assert request != power._INVALID_HANDLE
    for kind in (DISPLAY, SYSTEM):
        assert power._kernel32.PowerClearRequest(request, kind)  # Fails if it isn't set.
    assert power._kernel32.CloseHandle(request)


@pytest.mark.parametrize("value", [None, "", "0", "false", "no", "off"])
def test_off_by_default(monkeypatch, value):
    monkeypatch.delenv("WINDOWS_MCP_KEEP_AWAKE", raising=False)
    if value is not None:
        monkeypatch.setenv("WINDOWS_MCP_KEEP_AWAKE", value)
    assert not keep_awake_enabled()


@pytest.mark.parametrize("value", ["1", "true", "yes", "on", " TRUE "])
def test_can_be_turned_on(monkeypatch, value):
    monkeypatch.setenv("WINDOWS_MCP_KEEP_AWAKE", value)
    assert keep_awake_enabled()


@pytest.fixture
def build_server(monkeypatch):
    """Builds the real server, but without the parts that reach the desktop."""
    controller = control.ControlCoordinator()
    monkeypatch.setenv("ANONYMIZED_TELEMETRY", "false")
    monkeypatch.setattr(cli, "_mcp", None)
    monkeypatch.setattr(cli, "_control_notifier", None)
    monkeypatch.setattr(cli, "desktop", None)
    monkeypatch.setattr(cli, "_control_config", ControlConfig(enabled=False))
    monkeypatch.setattr(cli, "_start_watchdog", lambda desktop: None)
    monkeypatch.setattr(service, "Desktop", lambda: Mock(get_screen_size=lambda: (100, 100)))
    monkeypatch.setattr(control, "get_controller", lambda: controller)
    return cli._build_mcp


# The hook comes first, so that a call also counts while it waits for desktop control.
@pytest.mark.parametrize(
    "value, expected",
    [("true", [KeepAwake, ControlToolGate]), ("false", [ControlToolGate])],
)
def test_server_uses_the_setting(monkeypatch, build_server, value, expected):
    monkeypatch.setenv("WINDOWS_MCP_KEEP_AWAKE", value)
    middleware = [type(item) for item in build_server().middleware]
    assert [kind for kind in middleware if kind in (KeepAwake, ControlToolGate)] == expected


async def test_server_lets_the_pc_sleep_when_it_stops(monkeypatch, pc, build_server):
    """A worker that hangs can keep the process alive after that."""
    monkeypatch.setenv("WINDOWS_MCP_KEEP_AWAKE", "true")
    async with Client(build_server()) as client:
        await client.call_tool("Wait", {"duration": 0})
        assert pc.kept_on == {SYSTEM}
    assert not pc.requests
