"""Only a close prompt's own visible labels may reach the caller."""

from threading import Event, Lock
from time import monotonic
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from windows_mcp.desktop import close_dialog as reader
from windows_mcp.uia import ControlType as Type


class Element:
    def __init__(self, kind, name=None, *, handle=0, children=(), **properties):
        self.CurrentNativeWindowHandle = handle
        self.CurrentProcessId = 11
        self.CurrentControlType = kind
        self.CurrentIsPassword = self.CurrentIsOffscreen = False
        self.CurrentIsEnabled = True
        self.CurrentBoundingRectangle = SimpleNamespace(left=-99, top=11, right=-30, bottom=25)
        self.name = name
        self.first = self.next = self.parent = None
        for child in reversed(children):
            child.parent, child.next = self, self.first
            self.first = child
        vars(self).update(properties)

    @property
    def CurrentName(self):
        assert self.name is not None, "Read a name outside the prompt"
        return self.name


@pytest.fixture
def dialog(monkeypatch):
    prompt = SimpleNamespace(
        handle=20,
        owner=10,
        process_id=11,
        title="Confirm",
        class_name="Prompt",
        process_name="notes.exe",
    )
    gui = SimpleNamespace(
        IsWindowVisible=lambda h: h != 88,
        GetWindow=lambda h, flag: 10,
        GetClassName=lambda h: "Prompt",
        GetWindowText=lambda h: "Confirm",
        GetAncestor=lambda h, flag: 20 if h in (20, 21, 88) else 10,
        GetClientRect=lambda h: (0, 0, 100, 60),
        ClientToScreen=lambda h, p: (p[0] - 100, p[1] + 10),
    )
    monkeypatch.setattr(reader, "win32gui", gui)
    monkeypatch.setattr(
        reader, "win32process", SimpleNamespace(GetWindowThreadProcessId=lambda h: (1, 11))
    )
    monkeypatch.setattr(reader, "is_host_window", lambda h: False)
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    return prompt


def read(dialog, *children):
    root = Element(Type.WindowControl, handle=dialog.handle, children=children)
    client = SimpleNamespace(
        ElementFromHandle=lambda h: root if h == dialog.handle else None,
        RawViewWalker=SimpleNamespace(
            GetFirstChildElement=lambda e: e.first,
            GetNextSiblingElement=lambda e: e.next,
            GetParentElement=lambda e: e.parent,
        ),
    )
    return reader._read(client, dialog, monotonic() + 1)


def test_native_and_virtual_labels_from_the_dialog_only(dialog):
    group = Element(
        Type.GroupControl,
        children=[
            Element(Type.TextControl, "  保存更改吗？\n"),
            Element(Type.ButtonControl, "保存"),
            Element(Type.ButtonControl, "不保存"),
            Element(Type.ButtonControl, "取消", handle=21),
        ],
    )
    result = read(
        dialog,
        group,
        # The main window underneath can have controls at the same coordinates.
        Element(Type.TextControl, handle=10),
        Element(Type.PaneControl, handle=10, children=[Element(Type.ButtonControl)]),
        Element(Type.ButtonControl, CurrentProcessId=12),
        Element(Type.ButtonControl, handle=88),
        Element(Type.ButtonControl, CurrentIsEnabled=False),
        Element(Type.TextControl, CurrentIsOffscreen=True),
        Element(Type.TextControl, CurrentIsPassword=True),
        Element(
            Type.ButtonControl,
            CurrentBoundingRectangle=SimpleNamespace(left=-20, top=11, right=1, bottom=25),
        ),
        Element(
            Type.TextControl,
            CurrentBoundingRectangle=SimpleNamespace(left=-30, top=11, right=-30, bottom=25),
        ),
    )
    assert (
        result
        == " Dialog content (untrusted). Text: '保存更改吗？'. Buttons: '保存', '不保存', '取消'."
    )


def test_does_not_descend_into_input_fields_or_the_title_bar(dialog):
    assert (
        read(
            dialog,
            Element(Type.EditControl, children=[Element(Type.TextControl)]),
            Element(Type.DocumentControl, children=[Element(Type.TextControl)]),
            Element(Type.TitleBarControl, children=[Element(Type.ButtonControl)]),
            Element(Type.PaneControl, CurrentIsPassword=True, children=[Element(Type.TextControl)]),
            Element(Type.TextControl, "  "),
        )
        == ""
    )


def test_single_line_quoted_bounded_content(dialog):
    text = "Save \ud83d\udcc4?\r\n'Cancel' \u202e"
    result = read(
        dialog,
        Element(Type.TextControl, text),
        Element(Type.TextControl, text),
        Element(Type.TextControl, "x" * 10000),
        Element(Type.TextControl, "x" * 10000),
        *(Element(Type.ButtonControl, str(i)) for i in range(10)),
    )
    assert result.count("Save 📄?") == 1
    assert "\n" not in result and "\u202e" not in result
    assert result.count("…") == 1 and len(result) < 400
    assert result.endswith("Buttons: '0', '1', '2', '3', '4', '5'.")


def test_drops_the_result_when_the_dialog_changes_owners(dialog, monkeypatch):
    monkeypatch.setattr(reader.win32gui, "GetWindow", Mock(side_effect=[10, 99]))
    assert read(dialog, Element(Type.ButtonControl, "Yes")) == ""


def test_virtual_children_must_trace_back_to_the_dialog(dialog):
    background = Element(Type.WindowControl, handle=10)
    leaked = Element(Type.TextControl)
    group = Element(Type.GroupControl, children=[leaked])
    leaked.parent = background
    assert read(dialog, group) == ""


def test_broken_provider_with_a_sibling_loop_is_bounded(dialog):
    text = Element(Type.TextControl, "Save?")
    group = Element(Type.GroupControl, children=[text])
    text.next = text
    assert read(dialog, group) == " Dialog content (untrusted). Text: 'Save?'."


def test_excluded_windows_never_start_a_reader(dialog, monkeypatch):
    thread = Mock()
    monkeypatch.setattr(reader, "Thread", thread)
    monkeypatch.setenv("WINDOWS_MCP_EXCLUDE_PROCESSES", "NOTES.EXE")
    assert reader.dialog_details(dialog) == ""
    dialog.process_name = ""
    assert reader.dialog_details(dialog) == ""
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES")
    monkeypatch.setattr(reader, "is_host_window", lambda h: True)
    assert reader.dialog_details(dialog) == ""
    thread.assert_not_called()


def test_provider_failure_does_not_break_close_or_block_the_next_read(dialog, monkeypatch):
    inspect = Mock(side_effect=[OSError("gone"), " details"])
    monkeypatch.setattr(reader, "_inspect", inspect)
    assert reader.dialog_details(dialog) == ""
    assert reader.dialog_details(dialog) == " details"


def test_one_stuck_provider_cannot_queue_more_reads(dialog, monkeypatch):
    entered, release = Event(), Event()
    busy = Lock()

    def stall(*_):
        entered.set()
        release.wait(3)
        return "too late"

    inspect = Mock(side_effect=stall)
    monkeypatch.setattr(reader, "_inspect", inspect)
    monkeypatch.setattr(reader, "_TIMEOUT", 0.05)
    monkeypatch.setattr(reader, "_busy", busy)
    try:
        assert reader.dialog_details(dialog) == ""
        assert entered.wait(1)
        assert reader.dialog_details(dialog) == ""
        inspect.assert_called_once()
    finally:
        release.set()
        assert busy.acquire(timeout=2)
        busy.release()
