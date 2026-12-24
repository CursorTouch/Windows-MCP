"""App(mode="switch") and "resize" must pick the window they were asked for, or say that it is not there.

The name went to a fuzzy match that takes the best score from 70 up. Some other window
often reaches that: "Microsoft Excel" switched to a Microsoft Teams window, and what was
typed next went there. No real window is touched here: the window list is made up.
"""

import sys

import pytest

if sys.platform == "win32":
    from windows_mcp.desktop import service
    from windows_mcp.desktop.service import Desktop
    from windows_mcp.desktop.views import Status, Window
    from windows_mcp.desktop.window_list import WindowInfo
    from windows_mcp.tree.views import BoundingBox
else:
    pytestmark = pytest.mark.skip(reason="Desktop imports Windows-only pywin32 modules")

OPEN = [
    "Chat | Alex Kim | Microsoft Teams",
    "How to use Notepad and Word - Google Chrome",
    "*new 1 - Notepad++",
    "Untitled - Notepad",
    "Letter.docx - Word",
    "Inbox - sam@example.com - Outlook",
    "New tab - Personal - Microsoft\u200b Edge",
    "main.py - shop - Visual Studio Code",
    "Shop - Microsoft Visual Studio",
    "Administrator: Command Prompt",
    "holiday.mp4 - VLC media player",
    "Calculator",
    "(3) WhatsApp",
    "Downloads - File Explorer",
    "无标题 - 记事本",
    "Adsız - Not Defteri",
    "\u200fללא כותרת - \u200fפנקס רשימות",
]


@pytest.fixture
def switch(monkeypatch: pytest.MonkeyPatch):
    """Switch to *name* and return the index of the window that came to the front, and the answer."""

    def switch(name: str, titles: list[str]) -> tuple[int | None, str]:
        box = BoundingBox(left=0, top=0, right=800, bottom=600, width=800, height=600)
        windows = [
            Window(
                name=title,
                is_browser=title.endswith(("Chrome", "Edge", "Firefox")),
                depth=index,
                status=Status.NORMAL,
                bounding_box=box,
                handle=index + 1,
                process_id=index + 1,
            )
            for index, title in enumerate(titles)
        ]
        # The Win32 list, which is searched when no title matches, must not be less strict.
        win32_windows = [
            WindowInfo(
                handle=window.handle,
                title=window.name,
                class_name="AppClass",
                process_id=window.process_id,
                process_name="app.exe",
                status=window.status,
                bounding_box=box,
            )
            for window in windows
        ]
        monkeypatch.setattr(service.win32_windows, "list_windows", lambda: win32_windows)
        front: list[int] = []
        desktop = Desktop.__new__(Desktop)
        desktop.desktop_state = None
        monkeypatch.setattr(desktop, "get_windows", lambda: (windows, set()))
        monkeypatch.setattr(desktop, "_host_windows_suffix", lambda: "")
        monkeypatch.setattr(desktop, "bring_window_to_top", front.append)
        monkeypatch.setattr(service.uia, "IsIconic", lambda _: False)
        monkeypatch.setattr(service.win32gui, "GetForegroundWindow", lambda: front[-1])
        response, status = desktop.switch_app(name)
        assert (status == 0) == bool(front)
        return (front[0] - 1 if front else None), response

    return switch


@pytest.mark.parametrize(
    ("name", "titles"),
    [
        ("Microsoft Excel", ["Chat | Alex Kim | Microsoft Teams"]),
        ("Microsoft Paint", ["New tab - Personal - Microsoft\u200b Edge"]),
        ("Notepad++", ["Untitled - Notepad"]),
        ("Notepad", ["*new 1 - Notepad++"]),
        ("Steam", ["Chat | Alex Kim | Microsoft Teams"]),
        ("Device Manager", ["Task Manager"]),
        ("Report 2 - Word", ["Report 1 - Word"]),
        ("Report (2) - Word", ["Report (1) - Word"]),
        ("Visual Studio Code", ["Shop - Microsoft Visual Studio"]),
    ],
)
def test_a_window_that_is_not_open_does_not_bring_up_another_one(switch, name, titles) -> None:
    window, response = switch(name, titles)

    assert window is None
    assert response == f"Application {name.title()} not found. Similar windows: '{titles[0]}'."


@pytest.mark.parametrize(
    ("name", "title"),
    [
        ("Notepad", "Untitled - Notepad"),
        ("notepad.exe", "Untitled - Notepad"),
        ("Windows Notepad", "Untitled - Notepad"),
        ("Notepad++", "*new 1 - Notepad++"),
        ("Word", "Letter.docx - Word"),
        ("Microsoft Word", "Letter.docx - Word"),
        ("Letter.docx", "Letter.docx - Word"),
        ("Microsoft Outlook", "Inbox - sam@example.com - Outlook"),
        ("Chrome browser", "How to use Notepad and Word - Google Chrome"),
        ("Edge", "New tab - Personal - Microsoft\u200b Edge"),
        ("Visual Studio", "Shop - Microsoft Visual Studio"),
        ("VS Code", "main.py - shop - Visual Studio Code"),
        ("cmd", "Administrator: Command Prompt"),
        ("VLC", "holiday.mp4 - VLC media player"),
        ("calc", "Calculator"),
        ("Microsoft Word 2021", "Letter.docx - Word"),
        ("WhatsApp Desktop", "(3) WhatsApp"),
        ("Windows Explorer", "Downloads - File Explorer"),
        ("记事本", "无标题 - 记事本"),
        ("NOT DEFTERİ", "Adsız - Not Defteri"),
        ("פנקס רשימות", "\u200fללא כותרת - \u200fפנקס רשימות"),
    ],
)
def test_the_usual_names_of_a_program_find_its_window(switch, name, title) -> None:
    assert switch(name, OPEN)[0] == OPEN.index(title)


@pytest.mark.parametrize(
    ("name", "titles"),
    [
        ("New Tab - Google Chrome", ["Weather in Oslo - Google Chrome", "Calculator"]),
        ("Recipes \u2014 Mozilla Firefox", ["Trains \u2014 Mozilla Firefox", "Calculator"]),
        ("a.py - shop - Visual Studio Code", ["b.py - shop - Visual Studio Code", "Calculator"]),
        ("a.py - shop - Visual Studio Code", ["\u25cf a.py - shop - Visual Studio Code"]),
        ("(3) WhatsApp", ["(12) WhatsApp", "Calculator"]),
        ("45% complete", ["61% complete", "Calculator"]),
    ],
)
def test_a_window_is_found_after_its_title_has_changed(switch, name, titles) -> None:
    assert switch(name, titles)[0] == 0


def test_an_addition_in_parentheses_after_the_program_is_left_out(switch) -> None:
    titles = ["Calculator", "Letter.docx - Word (Unlicensed Product)"]

    assert switch("Microsoft Word", titles)[0] == 1
    # It still tells two windows apart.
    assert switch("Windows Terminal", ["Terminal (Preview)", "Terminal"])[0] == 1
    assert switch("Windows PowerShell (x86)", ["Windows PowerShell"])[0] is None


def test_another_tab_is_not_taken_when_the_browser_has_several_windows(switch) -> None:
    titles = ["Weather in Oslo - Google Chrome", "Mail - Google Chrome"]

    assert switch("New Tab - Google Chrome", titles)[0] is None


def test_the_exact_title_comes_first(switch) -> None:
    assert switch("Letter - Word", ["Copy of Letter - Word", "Letter - Word"])[0] == 1
    assert switch("★", ["Untitled - Notepad", "★"])[0] == 1


def test_the_front_one_of_several_windows_is_used(switch) -> None:
    assert switch("Notepad", ["Calculator", "Untitled - Notepad", "Untitled - Notepad"])[0] == 1
    assert switch("Word", ["Calculator", "Letter - Word", "Report - Word"])[0] == 1


def test_a_name_that_is_like_no_open_window(switch) -> None:
    assert switch("Figma", ["Calculator"]) == (None, "Application Figma not found.")
