"""Notification sends a toast without an app_id.

Windows shows a toast from a desktop program only under an AppUserModelID that belongs to a
Start menu shortcut, so the tool required the caller to pass a registered one in app_id, and a
call with only a title and a message was rejected (#494, #652). Without an app_id the toast is
now sent as Windows PowerShell: the toast script already runs in Windows PowerShell, and its
Start menu shortcut ships with Windows 10 and 11. An app_id the caller passes is used as before.

Nothing is shown: the notifications service gets a stand-in for PowerShellExecutor, so no
process starts.
"""

import re
from types import SimpleNamespace

import pytest
from fastmcp import Client, FastMCP

from windows_mcp import notifications
from windows_mcp.notifications import service
from windows_mcp.tools import notification

POWERSHELL_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"


@pytest.fixture
def sent(monkeypatch) -> list[tuple[str, str | None]]:
    """The scripts handed to PowerShell, with the shell each one asked for."""
    scripts: list[tuple[str, str | None]] = []

    def execute_command(command: str, timeout: int = 10, shell: str | None = None):
        scripts.append((command, shell))
        return "", 0

    monkeypatch.setattr(
        service, "PowerShellExecutor", SimpleNamespace(execute_command=execute_command)
    )
    return scripts


@pytest.fixture
def server() -> FastMCP:
    mcp = FastMCP("notification")
    notification.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)
    return mcp


def app_id_of(script: str) -> str:
    """The AppUserModelID the toast script passes to CreateToastNotifier."""
    assert "CreateToastNotifier($appId)" in script
    return re.search(r"^\$appId = '(.*)'$", script, re.MULTILINE).group(1)


async def call_notification(server: FastMCP, arguments: dict) -> str:
    async with Client(server) as client:
        result = await client.call_tool("Notification", arguments, raise_on_error=False)
    assert not result.is_error, result.content[0].text
    return result.content[0].text


async def test_only_title_and_message_are_required(server):
    async with Client(server) as client:
        tool = next(t for t in await client.list_tools() if t.name == "Notification")

    assert set(tool.input_schema["required"]) == {"title", "message"}
    assert "app_id" in tool.input_schema["properties"]
    # A toast changes nothing on disk or in an app, so it is not destructive.
    assert tool.annotations.destructiveHint is False


async def test_toast_without_app_id_is_sent_as_windows_powershell(server, sent):
    text = await call_notification(server, {"title": "Build", "message": "Done"})

    assert text == 'Notification sent: "Build" - Done'
    [(script, shell)] = sent
    assert app_id_of(script) == POWERSHELL_APP_ID
    assert shell == "powershell"


@pytest.mark.parametrize("app_id", ["", "   ", None], ids=["empty", "spaces", "null"])
async def test_blank_app_id_falls_back_to_windows_powershell(server, sent, app_id):
    await call_notification(server, {"title": "Build", "message": "Done", "app_id": app_id})

    [(script, _)] = sent
    assert app_id_of(script) == POWERSHELL_APP_ID


@pytest.mark.parametrize(
    "app_id",
    [
        "Microsoft.Windows.Explorer",
        "Microsoft.WindowsNotepad_8wekyb3d8bbwe!App",
        "  Microsoft.Windows.Explorer  ",
    ],
)
async def test_explicit_app_id_is_used_as_given(server, sent, app_id):
    text = await call_notification(server, {"title": "Build", "message": "Done", "app_id": app_id})

    assert text == 'Notification sent: "Build" - Done'
    [(script, shell)] = sent
    assert app_id_of(script) == app_id
    assert POWERSHELL_APP_ID not in script
    assert shell == "powershell"


def test_service_defaults_to_windows_powershell(sent):
    notifications.send_notification("Build", "Done")
    notifications.send_notification("Build", "Done", "Microsoft.Windows.Explorer")

    assert [app_id_of(script) for script, _ in sent] == [
        POWERSHELL_APP_ID,
        "Microsoft.Windows.Explorer",
    ]
