"""Snapshot has to answer before the MCP client gives up, also if a program is slow (#383, #567).

Nothing ended a capture that takes long. A client that waits for 60 seconds lost the whole answer,
and the server was still busy with it when the next tool was called.

The fakes are those of test_wait_for_deadline.py: the tool and what is below it are the real ones,
and each call into a program moves a fake clock on.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence
from types import SimpleNamespace

import pytest

from tests.test_wait_for_deadline import FakeUI, FakeWindow, _groups, _hung, _list
from windows_mcp.tools import _snapshot_helpers, snapshot
from windows_mcp.uia import Rect

WHOLE_SCREEN = [0, 0, 1920, 1080]


class SnapshotUI(FakeUI):
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        super().__init__(monkeypatch)
        self.listing_seconds = 0.0  # to list the windows, before the first one is read
        clock = SimpleNamespace(monotonic=self.clock.monotonic, perf_counter=self.clock.monotonic)
        monkeypatch.setattr(_snapshot_helpers, "time", clock)
        # register() sets these two, and other tests use them.
        monkeypatch.setattr(snapshot, "state_tool", snapshot.state_tool)
        monkeypatch.setattr(snapshot, "screenshot_tool", snapshot.screenshot_tool)

    def snapshot(
        self,
        *windows: FakeWindow,
        popups: Sequence[FakeWindow] = (),
        region: list[int] | None = None,
    ) -> tuple[float, str]:
        """Call Snapshot. Return how many seconds it took, and the UI tree in its answer.

        Snapshot lists `windows`, but not `popups`. It reads the first window and the popups, and
        with a region also the other windows.
        """
        desktop = self.desktop([*windows, *popups])

        def get_windows(controls_handles: list[int]) -> tuple[list, set[int]]:
            self.clock.sleep(self.listing_seconds)
            handles = controls_handles[: len(windows)]
            return [self._listed(handle) for handle in handles], set(handles)

        desktop.get_windows = get_windows
        desktop.parse_region_selection = lambda region: region and Rect(*region)
        tools: dict[str, Callable] = {}
        mcp = SimpleNamespace(tool=lambda *, name, **_: lambda func: tools.setdefault(name, func))
        snapshot.register(mcp, get_desktop=lambda: desktop, get_analytics=lambda: None)
        started = self.clock.now
        answer = asyncio.run(tools["Snapshot"](region=region))[0]
        return self.clock.now - started, answer.partition("UI Tree:\n")[2]


@pytest.fixture
def ui(monkeypatch: pytest.MonkeyPatch) -> SnapshotUI:
    for name in ("EXCLUDE_PROCESSES", "MAX_TREE_ELEMENTS", "MAX_TREE_SECONDS"):
        monkeypatch.delenv(f"WINDOWS_MCP_{name}", raising=False)
    return SnapshotUI(monkeypatch)


def _slow_window() -> FakeWindow:
    """Reading its 400 buttons takes 98 seconds. The walk starts with the last one."""
    window = _groups(40)
    window.call_seconds = 0.2
    return window


def test_a_slow_window_is_read_for_40_seconds(ui: SnapshotUI) -> None:
    seconds, tree = ui.snapshot(_slow_window(), popups=[FakeWindow("")])

    assert seconds == pytest.approx(40, abs=0.5)
    assert '"Item 399"' in tree
    assert '"Item 0"' not in tree
    assert tree.endswith(
        '\n\n... [incomplete: time ran out while reading "Orders", so elements can be missing. '
        "Not read: unlisted windows such as menus or the taskbar. Another Snapshot would start "
        "over. Call Screenshot to see the screen without the UI tree, or bring the window you need "
        'to the front with the App tool (mode="switch"), because that one is read first. '
        "WINDOWS_MCP_EXCLUDE_PROCESSES skips a slow program, and WINDOWS_MCP_MAX_TREE_SECONDS "
        "allows more time if the client waits that long.]"
    )


@pytest.mark.parametrize(("limit", "expected", "note"), [("5", 5, True), ("0", 98, False)])
def test_the_limit_can_be_changed(
    ui: SnapshotUI, monkeypatch: pytest.MonkeyPatch, limit: str, expected: float, note: bool
) -> None:
    monkeypatch.setenv("WINDOWS_MCP_MAX_TREE_SECONDS", limit)

    seconds, tree = ui.snapshot(_slow_window())

    assert seconds == pytest.approx(expected, abs=0.5)
    assert ("time ran out" in tree) is note
    assert ('"Item 0"' in tree) is not note


def test_a_slow_window_does_not_use_up_the_time_of_the_one_in_front(ui: SnapshotUI) -> None:
    front = _list(20, call_seconds=0.01)
    front.name = front.root.CachedName = "Notes"
    slow = _slow_window()
    slow.name = slow.root.CachedName = "Orders\nMay"
    windows = [front, slow, FakeWindow("Mail"), FakeWindow("Invoices")]

    seconds, tree = ui.snapshot(*windows, region=WHOLE_SCREEN)

    assert seconds == pytest.approx(40, abs=0.5)
    assert tree.partition('window "Orders')[0].count('"Item ') == 20
    assert (
        '[incomplete: time ran out while reading "Orders\\nMay", so elements can be missing. '
        'Not read: "Mail" (handle 3), "Invoices" (handle 4). Another Snapshot'
    ) in tree


def test_many_windows_that_hang_do_not_take_longer(ui: SnapshotUI) -> None:
    # Each of them takes 2 seconds.
    seconds, tree = ui.snapshot(_list(20, call_seconds=0.01), popups=[_hung()] * 30)

    assert seconds == pytest.approx(40, abs=2)
    assert tree.count('"Item ') == 20
    assert "[incomplete: time ran out, so elements can be missing. Not read: unlisted" in tree
    assert "[incomplete: 20 windows failed UI Automation capture" in tree


def test_the_time_to_list_the_windows_counts(ui: SnapshotUI) -> None:
    ui.listing_seconds = 15

    seconds, _ = ui.snapshot(_slow_window())

    assert seconds == pytest.approx(40, abs=0.5)

    # If the list alone takes too long, there is still time to read a window that isn't slow.
    ui.listing_seconds = 45

    seconds, tree = ui.snapshot(_list(20, call_seconds=0.01))

    assert seconds == pytest.approx(45, abs=0.5)
    assert tree.count('"Item ') == 20
    assert "time ran out" not in tree


def test_wait_for_keeps_its_own_timeout(ui: SnapshotUI) -> None:
    seconds, answer = ui.wait_for(
        [_slow_window()], condition="text_exists", text="Item 0", timeout=100
    )

    assert answer.endswith("text 'Item 0' appeared.")
    assert seconds > 80
