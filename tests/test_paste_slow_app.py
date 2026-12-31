"""Type must leave its text on the clipboard until the app has pasted it.

Text of 20 characters or more is pasted. The app reads the clipboard when it gets to
Ctrl+V, but the user's clipboard was put back less than 0.1 s after the keys were sent.
An app that was busy for longer pasted that instead: whatever the user had copied before.
The same happened when another program kept Type from using the clipboard at all.

The app, the clipboard and the time are simulated, so no test waits or uses the real
clipboard.
"""

from collections.abc import Callable
from types import SimpleNamespace

import pytest

from windows_mcp.desktop import service
from windows_mcp.desktop.service import Desktop

OLD = "what the user copied"
TEXT = "Hi Ann, the meeting moves to 3 pm."

ControlType = service.uia.ControlType


class App:
    """An app with one focused field, a clipboard and a clock.

    The app needs *per_key* seconds for each key, and reads the clipboard only when it
    gets to Ctrl+V.
    """

    ControlTypeName = "EditControl"
    Name = ClassName = ""
    NativeWindowHandle = 0
    IsReadOnly = False

    def __init__(self) -> None:
        self.now = 0.0
        self.per_key = 0.0
        self.text = ""
        self.clipboard = OLD
        self.keys: list[str] = []
        self._queue: list[tuple[float, str]] = []
        self._free_at = 0.0
        self.ControlType = ControlType.EditControl
        self.password = False
        self.readable = True
        # Whether a question about the field waits until the app gets to its next key.
        self.answers_late = False
        # What an empty field says. A rich text field can keep a line break.
        self.empty = ""
        # The pieces of text in a web field, each with its AriaProperties.
        self.pieces: Callable[[], list[tuple[str, str]]] = lambda: [(self.text, "")]
        # Whether other people or the page itself change the text all the time.
        self.live = False

    def send_keys(self, key: str, interval: float = 0.01, waitTime: float = 0.5) -> None:
        self.keys.append(key)
        self._free_at = max(self._free_at, self.now) + self.per_key
        self._queue.append((self._free_at, key))
        self.sleep(waitTime)

    def SetValue(self, value: str, waitTime: float = 0.5) -> None:
        assert value == ""
        self.send_keys("SetValue", waitTime=waitTime)

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        while self._queue and self._queue[0][0] <= self.now:
            key = self._queue.pop(0)[1]
            if key == "{Ctrl}v":
                self.text = self.text.removesuffix(self.empty) + self.clipboard
            elif key in ("{Back}", "SetValue"):
                self.text = self.empty
            elif not key.startswith("{"):
                self.text += key

    def set_clipboard(self, text: str) -> bool:
        self.clipboard = text
        return True

    @property
    def IsPassword(self) -> bool:  # Type asks this before it reads the text.
        if self.answers_late and self._queue:
            self.now = max(self.now, self._queue[0][0] - 0.01)
        return self.password

    def GetPattern(self, pattern_id: int) -> "App | None":
        value_pattern = pattern_id == service.uia.PatternId.ValuePattern
        return self if value_pattern and self.readable else None

    def FindAll(self, scope: int, condition: object) -> list[SimpleNamespace]:
        return [SimpleNamespace(Name=name, AriaProperties=aria) for name, aria in self.pieces()]

    @property
    def Value(self) -> str:
        return f"{self.text} ({self.now:.2f} s)" if self.live else self.text


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> App:
    app = App()
    uia = service.uia
    monkeypatch.setattr(service, "sleep", app.sleep)
    monkeypatch.setattr(service, "perf_counter", lambda: app.now)
    monkeypatch.setattr(uia, "SendKeys", app.send_keys)
    monkeypatch.setattr(uia, "Click", lambda *args, **kwargs: None)
    monkeypatch.setattr(uia, "GetFocusedControl", lambda: app)
    monkeypatch.setattr(uia, "ControlsAreSame", lambda a, b: a is b)
    monkeypatch.setattr(uia, "CreatePropertyCondition", lambda property_id, value: None)
    monkeypatch.setattr(uia, "GetClipboardText", lambda: app.clipboard)
    monkeypatch.setattr(uia, "SetClipboardText", app.set_clipboard)
    monkeypatch.setattr(uia, "GetClipboardSnapshot", lambda: [app.clipboard])
    monkeypatch.setattr(uia, "SetClipboardSnapshot", lambda saved: app.set_clipboard(*saved))
    monkeypatch.setattr(Desktop, "_validate_screen_point", staticmethod(lambda x, y: None))
    monkeypatch.setattr(Desktop, "_refuse_if_blocked", lambda self, x, y: None)
    return app


@pytest.fixture
def type_text(app: App) -> Callable[..., str]:
    """Type into the field, then let the app finish its work."""

    def type_text(**options: object) -> str:
        note = Desktop.__new__(Desktop).type((1, 2), TEXT, **options)
        app.sleep(10)
        return note

    return type_text


EDIT: dict[str, object] = {}
DOCUMENT = {"ControlType": ControlType.DocumentControl}
LIVE = {**DOCUMENT, "live": True}
UNREADABLE = {"readable": False}
PASSWORD = {"password": True}


@pytest.mark.parametrize(
    ("field", "busy"),
    [(EDIT, 2.9), (DOCUMENT, 2.9), (LIVE, 0.3), (LIVE, 2.9), (UNREADABLE, 0.3), (PASSWORD, 0.3)],
    ids=["edit", "document", "live-0.3s", "live", "unreadable", "password"],
)
def test_a_busy_app_does_not_paste_the_old_clipboard(
    app: App, type_text: Callable[..., str], field: dict[str, object], busy: float
) -> None:
    for name, value in field.items():
        setattr(app, name, value)
    app.per_key = busy

    type_text()

    assert app.text == TEXT
    assert app.clipboard == OLD


@pytest.mark.parametrize("field", [EDIT, DOCUMENT, PASSWORD], ids=["edit", "document", "password"])
def test_an_app_that_answers_late_still_gets_the_text(
    app: App, type_text: Callable[..., str], field: dict[str, object]
) -> None:
    # A native app that is busy answers UI Automation when it is free again, and only
    # then gets to Ctrl+V.
    for name, value in field.items():
        setattr(app, name, value)
    app.per_key = 3.0
    app.answers_late = True

    type_text()

    assert app.text == TEXT
    assert app.clipboard == OLD


def test_type_does_not_wait_for_an_app_that_keeps_up(app: App) -> None:
    assert Desktop.__new__(Desktop).type((1, 2), TEXT) == f"Field reads back '{TEXT}'."

    # Before and after Ctrl+V, as always.
    assert app.now == pytest.approx(0.05 + 0.05)
    assert app.clipboard == OLD


@pytest.mark.parametrize("when", ["paste", "restore"])
def test_type_checks_focus_before_submitting_a_paste(
    app: App, monkeypatch: pytest.MonkeyPatch, when: str
) -> None:
    other = App()

    def focused() -> App:
        if app.text == TEXT and (when == "paste" or app.clipboard == OLD):
            return other
        return app

    monkeypatch.setattr(service.uia, "GetFocusedControl", focused)
    with pytest.raises(RuntimeError, match="focus moved.*Enter was not pressed"):
        Desktop.__new__(Desktop).type((1, 2), TEXT, clear=True, press_enter=True)

    assert app.text == TEXT
    assert app.clipboard == OLD
    assert "{Enter}" not in app.keys


@pytest.mark.parametrize("popup", [False, True])
def test_type_rechecks_a_highlighted_result_after_clipboard_restore(
    app: App, monkeypatch: pytest.MonkeyPatch, popup: bool
) -> None:
    result, dialog = App(), App()
    result.ControlType = ControlType.ListItemControl
    dialog.ControlType = ControlType.WindowControl

    def focused() -> App:
        if app.text != TEXT:
            return app
        return dialog if popup and app.clipboard == OLD else result

    monkeypatch.setattr(service.uia, "GetFocusedControl", focused)
    desktop = Desktop.__new__(Desktop)
    if popup:
        with pytest.raises(RuntimeError, match="Enter was not pressed"):
            desktop.type((1, 2), TEXT, clear=True, press_enter=True)
        assert "{Enter}" not in app.keys
    else:
        desktop.type((1, 2), TEXT, clear=True, press_enter=True)
        assert app.keys[-1] == "{Enter}"

    assert app.text == TEXT
    assert app.clipboard == OLD


def test_type_gives_up_on_text_that_never_arrives(app: App) -> None:
    app.per_key = 60.0

    with pytest.raises(RuntimeError, match="did not arrive.*Enter was not pressed"):
        Desktop.__new__(Desktop).type((1, 2), TEXT, press_enter=True)

    assert app.now < 4.25
    assert app.clipboard == OLD


def test_type_does_not_wait_long_for_a_field_that_shortens_the_text(
    app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(App, "Value", property(lambda app: app.text[:10]))
    app.ControlType = ControlType.DocumentControl

    Desktop.__new__(Desktop).type((1, 2), TEXT)

    assert app.now < 0.75


@pytest.mark.parametrize("empty", ["", "\n"], ids=["text", "rich text"])
@pytest.mark.parametrize("busy", [0.0, 0.2, 0.9])
def test_a_busy_app_keeps_the_text_after_a_clear(
    app: App, type_text: Callable[..., str], busy: float, empty: str
) -> None:
    app.text, app.empty = "old value", empty
    app.per_key = busy

    type_text(clear=True)

    assert app.text == TEXT
    assert app.clipboard == OLD
    assert "SetValue" not in app.keys  # it could come after the text


READ_ONLY = "readonly=true;expanded=false;multiline=false"
PLACEHOLDER = "Write a message\n"


@pytest.mark.parametrize("empty", ["", "\n", PLACEHOLDER])
def test_clear_only_can_submit_an_empty_editor(app: App, empty: str) -> None:
    app.text, app.empty = "old value", empty
    app.pieces = lambda: [("Write a message", READ_ONLY), ("\n", "expanded=false")]

    Desktop.__new__(Desktop).type((1, 2), "", clear=True, press_enter=True)

    assert app.text == empty
    assert app.keys.count("{Enter}") == 1


def test_clear_only_can_submit_an_empty_date_mask(app: App) -> None:
    app.text, app.empty = "12/31/2026", "__/__/____"

    Desktop.__new__(Desktop).type((1, 2), "", clear=True, press_enter=True)

    assert app.text == "__/__/____"
    assert app.keys.count("{Enter}") == 1


def test_clear_only_rejects_a_partially_filled_date_mask(app: App) -> None:
    app.text, app.empty = "12/31/2026", "12/__/____"

    with pytest.raises(RuntimeError, match="Enter was not pressed"):
        Desktop.__new__(Desktop).type((1, 2), "", clear=True, press_enter=True)

    assert "{Enter}" not in app.keys


@pytest.mark.parametrize("old", [PLACEHOLDER, "old value"], ids=["empty", "old text"])
@pytest.mark.parametrize("busy", [0.0, 0.4])
def test_a_placeholder_is_not_text_to_clear(app: App, busy: float, old: str) -> None:
    """Chromium reports the placeholder of an empty chat box as the text of the field."""
    app.text, app.empty = old, PLACEHOLDER
    app.per_key = busy
    app.pieces = lambda: (
        [("Write a message", READ_ONLY), ("\n", "expanded=false")]
        if app.text == PLACEHOLDER
        else [(app.text, "expanded=false")]
    )

    note = Desktop.__new__(Desktop).type((1, 2), TEXT, clear=True)

    assert app.text == TEXT
    assert "SetValue" not in app.keys
    assert note.startswith("Cleared ")
    # As long as an app needs for the keys, but never the 3 seconds for a busy one.
    assert app.now < 1.0 + 5 * busy


@pytest.mark.parametrize(
    "pieces",
    [
        [("@Ann Lee", READ_ONLY), (" hello", "expanded=false")],
        [("A note", READ_ONLY)],
        [("hello", "")],
        [("hello", "readonly=false")],
        [],
    ],
    ids=["mention", "read-only block", "no properties", "editable", "no text elements"],
)
def test_other_text_is_not_taken_for_a_placeholder(
    app: App, type_text: Callable[..., str], pieces: list[tuple[str, str]]
) -> None:
    app.text = app.empty = "".join(name for name, _ in pieces) or "hello"
    app.pieces = lambda: pieces

    note = type_text(clear=True)

    assert "SetValue" in app.keys
    assert "still held text after clearing" in note


def test_a_value_that_is_set_is_waited_for(app: App, type_text: Callable[..., str]) -> None:
    """The keys clear only one line of a rich text field, so its value is set as well."""
    app.text, app.empty = "one\ntwo", "one\n"
    app.per_key = 0.4
    set_value = app.SetValue

    def clear_all(value: str, waitTime: float) -> None:
        app.empty = ""
        set_value(value, waitTime)

    app.SetValue = clear_all

    type_text(clear=True)

    assert app.text == TEXT


def test_a_late_clear_is_not_taken_for_the_paste(
    app: App, monkeypatch: pytest.MonkeyPatch, type_text: Callable[..., str]
) -> None:
    # A native edit box: WM_GETTEXT reads it, but only the keys can clear it.
    app.readable = False
    app.ClassName, app.NativeWindowHandle = "Edit", 0x1234
    monkeypatch.setattr(service.uia, "GetWindowLong", lambda handle, index: 0)
    monkeypatch.setattr(service.uia, "GetEditText", lambda handle: app.text)
    app.text = "old value"
    app.per_key = 0.2

    type_text(clear=True)

    assert app.text == TEXT
    assert app.clipboard == OLD


@pytest.mark.parametrize("busy", [0.3, 2.9])
def test_the_same_text_in_the_field_is_not_taken_for_the_paste(
    app: App, type_text: Callable[..., str], busy: float
) -> None:
    app.text = TEXT
    app.per_key = busy

    type_text()

    assert app.text == TEXT + TEXT
    assert app.clipboard == OLD


def test_text_is_pasted_once_the_clipboard_is_free(
    app: App, monkeypatch: pytest.MonkeyPatch, type_text: Callable[..., str]
) -> None:
    snapshot = service.uia.GetClipboardSnapshot
    monkeypatch.setattr(
        service.uia, "GetClipboardSnapshot", lambda: snapshot() if app.now > 0.6 else None
    )

    type_text()

    assert app.keys == ["{Ctrl}v"]
    assert app.text == TEXT
    assert app.clipboard == OLD


@pytest.mark.parametrize("function", ["GetClipboardSnapshot", "SetClipboardText"])
def test_text_is_typed_by_keys_while_another_program_uses_the_clipboard(
    app: App, monkeypatch: pytest.MonkeyPatch, type_text: Callable[..., str], function: str
) -> None:
    monkeypatch.setattr(service.uia, function, lambda *args: None)

    note = type_text()

    assert "{Ctrl}v" not in app.keys
    assert note == f"Field reads back '{TEXT}'."
    assert app.text == TEXT
    assert app.clipboard == OLD
