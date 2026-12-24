"""App(mode="launch") must open the program it was asked for, or say that it is not there.

The name went to a fuzzy match that takes the best score from 70 up, and some other
program nearly always reaches that: "Microsoft Excel" opened Microsoft Solitaire
Collection on a PC without Office. Nothing is launched here: the Start menu and
PowerShell are stand-ins.
"""

import sys

import pytest

if sys.platform == "win32":
    from windows_mcp.desktop.service import Desktop
    from windows_mcp.powershell import PowerShellExecutor
else:
    pytestmark = pytest.mark.skip(reason="Desktop imports Windows-only pywin32 modules")

WINDOWS_APPS = [
    "Calculator",
    "Calendar",
    "File Explorer",
    "Microsoft 365 Copilot",
    "Microsoft Edge",
    "Microsoft Solitaire Collection",
    "Microsoft Store",
    "Notepad",
    "Paint",
    "Photos",
    "Print Management",
    "Remote Desktop Connection",
    "Settings",
    "System Configuration",
    "Task Manager",
    "Windows Defender Firewall with Advanced Security",
    "Windows Media Player Legacy",
]
OTHER_APPS = [
    "7-Zip File Manager",
    "7-Zip Help",
    "Adobe Digital Editions",
    "Adobe Photoshop 2026",
    "Chrome Remote Desktop",
    "Developer PowerShell for VS 2022",
    "Discord",
    "Git Bash",
    "Git CMD",
    "Google Chrome",
    "Microsoft Visual Studio Installer",
    "Notepad++",
    "Outlook (classic)",
    "PowerPoint",
    "Visual Studio 2026",
    "Visual Studio Code",
    "VLC media player",
    "Windows PowerShell",
    "Word",
    "Görev Yöneticisi",
    "Hızlı Yardım",
    "Komut İstemi",
    "谷歌浏览器",
    "कैलकुलेटर",
]


@pytest.fixture
def launch(monkeypatch: pytest.MonkeyPatch):
    """Launch *name* and return the Start menu entry that was started, and the answer."""

    def launch(name: str, installed: list[str]) -> tuple[str | None, str]:
        started: list[str] = []

        def execute_command(command: str, *_: object) -> tuple[str, int]:
            started.append(command.removeprefix("Start-Process 'shell:AppsFolder\\").rstrip("'"))
            return "", 0

        monkeypatch.setattr(PowerShellExecutor, "execute_command", staticmethod(execute_command))
        desktop = Desktop.__new__(Desktop)
        apps = {app.lower(): app for app in installed}
        monkeypatch.setattr(desktop, "get_apps_from_start_menu", lambda: apps)
        monkeypatch.setattr(desktop, "_check_app_exists", lambda _: True)
        response, status, _ = desktop.launch_app(name)
        assert (status == 0) == bool(started)
        return (started[0] if started else None), response

    return launch


@pytest.mark.parametrize(
    "name",
    [
        "Microsoft Excel",
        "Microsoft Teams",
        "PowerPoint",
        "Notepad++",
        "Photoshop",
        "Docker Desktop",
        "VLC Player",
        "Steam",
        "Device Manager",
        "Windows Update",
        "Windows App",
        "Tor Browser",
        "Arc",
    ],
)
def test_a_program_that_is_not_installed_does_not_open_another_one(launch, name: str) -> None:
    started, response = launch(name, WINDOWS_APPS)

    assert started is None
    assert response.startswith(f"{name.title()} not found in start menu.")


@pytest.mark.parametrize(
    ("name", "app"),
    [
        ("notepad", "Notepad"),
        ("Notepad++", "Notepad++"),
        ("Photoshop", "Adobe Photoshop 2026"),
        ("Git", "Git Bash"),
        ("VLC Player", "VLC media player"),
        ("Chrome", "Google Chrome"),
        ("Edge", "Microsoft Edge"),
        ("MS Edge", "Microsoft Edge"),
        ("Microsoft Word", "Word"),
        ("Microsoft Outlook", "Outlook (classic)"),
        ("Discord app", "Discord"),
        ("Windows Calculator", "Calculator"),
        ("7-Zip", "7-Zip File Manager"),
        ("Visual Studio", "Visual Studio 2026"),
        ("PowerShell", "Windows PowerShell"),
        ("VS Code", "Visual Studio Code"),
        ("VSCode", "Visual Studio Code"),
        ("Power Point", "PowerPoint"),
        ("7zip", "7-Zip File Manager"),
        ("Chrome browser", "Google Chrome"),
        ("chrome.exe", "Google Chrome"),
        ("calc", "Calculator"),
        ("mspaint", "Paint"),
        ("Windows Explorer", "File Explorer"),
        ("komut istemi", "Komut İstemi"),
        ("GÖREV YÖNETİCİSİ", "Görev Yöneticisi"),
        ("HIZLI YARDIM", "Hızlı Yardım"),
        ("浏览器", "谷歌浏览器"),
    ],
)
def test_the_usual_names_of_a_program_open_it(launch, name: str, app: str) -> None:
    assert launch(name, WINDOWS_APPS + OTHER_APPS)[0] == app


def test_powershell_opens_version_7_where_it_is_installed(launch) -> None:
    installed = ["Windows PowerShell", "PowerShell 7 (x64)"]

    assert launch("PowerShell", installed)[0] == "PowerShell 7 (x64)"
    assert launch("Windows PowerShell", installed)[0] == "Windows PowerShell"


def test_vowel_signs_do_not_split_a_name_into_letters(launch) -> None:
    # Mail is not Calculator, although every consonant of it is in there.
    assert launch("मेल", ["कैलकुलेटर"])[0] is None


def test_a_misspelled_name_is_answered_with_the_similar_ones(launch) -> None:
    started, response = launch("Calculater", WINDOWS_APPS)

    assert started is None
    assert response == "Calculater not found in start menu. Similar names: calculator."


def test_a_name_that_is_like_no_other_gets_no_similar_ones(launch) -> None:
    assert launch("Figma", ["Notepad"]) == (None, "Figma not found in start menu.")
