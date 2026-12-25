"""A window that closes while the windows are listed is left out, and the others stay.

Only the lookup of a window by its handle was guarded. When a window closed after that, the
error from reading it emptied the whole list, and App said "No windows found on the desktop."

Nothing here reaches a real window: the UI Automation elements are fakes.
"""

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from _ctypes import COMError

import windows_mcp.uia as uia
from windows_mcp.desktop.service import Desktop

SERVICE = "windows_mcp.desktop.service"
NAMES = {1: "Notepad", 2: "Closing", 3: "Word"}


class FakeWindow(uia.WindowControl):
    """An app window whose property ``fails`` raises like that of a closed window."""

    def __init__(self, handle: int, fails: str = ""):  # Control.__init__ is skipped on purpose.
        self._fake_handle = handle
        self._fails = fails

    def _read(self, what: str, value):
        if what == self._fails:
            raise COMError(-2147220991, "An event was unable to invoke any of the subscribers", ())
        return value

    Name = property(lambda self: self._read("Name", NAMES[self._fake_handle]))
    ClassName = property(lambda self: "FakeWindowClass")
    NativeWindowHandle = property(lambda self: self._read("Handle", self._fake_handle))
    ProcessId = property(lambda self: self._read("ProcessId", 5000))
    BoundingRectangle = property(lambda self: self._read("Rect", uia.Rect(0, 0, 800, 600)))

    def GetPattern(self, pattern_id):
        return self._read("Pattern", SimpleNamespace(CanMinimize=True, CanMaximize=True))


@pytest.mark.parametrize("fails", ["Name", "Pattern", "Rect", "ProcessId", "Handle"])
def test_other_windows_stay_listed(fails):
    controls = {1: FakeWindow(1), 2: FakeWindow(2, fails), 3: FakeWindow(3)}
    with (
        patch.object(Desktop, "__init__", lambda self: None),
        patch.object(Desktop, "is_window_browser", return_value=False),
        patch(f"{SERVICE}.is_host_window", return_value=False),
        patch(f"{SERVICE}._excluded_process_names", return_value=set()),
        patch(f"{SERVICE}.uia.ControlFromHandle", side_effect=controls.__getitem__),
    ):
        windows, handles = Desktop().get_windows([1, 2, 3])

    assert [(window.name, window.depth) for window in windows] == [("Notepad", 0), ("Word", 2)]
    assert handles == {1, 3}
