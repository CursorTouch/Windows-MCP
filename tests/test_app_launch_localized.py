import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

if sys.platform == "win32":
    from windows_mcp.desktop import service
    from windows_mcp.desktop.service import Desktop
    from windows_mcp.powershell import PowerShellExecutor
else:
    pytestmark = pytest.mark.skip(reason="Desktop imports Windows-only pywin32 modules")


class _Folder:
    def __init__(self, items: dict[str, str]):
        self._items = items

    def Items(self):
        return [SimpleNamespace(Name=name, Path=path) for name, path in self._items.items()]

    def ParseName(self, app_id: str):
        return object() if app_id in self._items.values() else None


def _use_apps_folder(monkeypatch: pytest.MonkeyPatch, folder: "_Folder | None") -> None:
    shell_app = SimpleNamespace(NameSpace=lambda _: folder)
    monkeypatch.setattr(service, "_shell_application", lambda: shell_app)


def _record_shell_execute(monkeypatch: pytest.MonkeyPatch, process_handle=None) -> list[dict]:
    calls: list[dict] = []

    def shell_execute_ex(**kwargs):
        calls.append(kwargs)
        return {"hInstApp": 42, "hProcess": process_handle}

    monkeypatch.setattr(service.shell, "ShellExecuteEx", shell_execute_ex)
    return calls


@pytest.fixture(autouse=True)
def no_powershell(monkeypatch: pytest.MonkeyPatch) -> None:
    def execute_command(command: str, *_: object) -> tuple[str, int]:
        pytest.fail(f"App launch started PowerShell: {command}")

    monkeypatch.setattr(PowerShellExecutor, "execute_command", staticmethod(execute_command))


def test_start_menu_apps_include_localized_appsfolder_name(monkeypatch: pytest.MonkeyPatch) -> None:
    app_id = "Microsoft.WindowsNotepad_8wekyb3d8bbwe!App"
    _use_apps_folder(monkeypatch, _Folder({"记事本": app_id}))
    calls = _record_shell_execute(monkeypatch)

    assert Desktop.__new__(Desktop).launch_app("记事本") == ("", 0, 0)
    assert calls[-1]["lpFile"] == f"shell:AppsFolder\\{app_id}"


def test_start_menu_shortcut_fallback_is_preserved_when_appsfolder_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    shortcut_apps = {
        "legacy app": r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Legacy.lnk"
    }
    _use_apps_folder(monkeypatch, None)
    desktop = Desktop.__new__(Desktop)
    monkeypatch.setattr(desktop, "_get_apps_from_shortcuts", lambda: shortcut_apps)

    assert desktop.get_apps_from_start_menu() == shortcut_apps


def test_launching_a_path_returns_the_started_process_id(monkeypatch: pytest.MonkeyPatch) -> None:
    exe_path = r"C:\Program Files\Legacy\legacy.exe"
    _use_apps_folder(monkeypatch, _Folder({"Legacy App": exe_path}))
    process_handle = SimpleNamespace(Close=lambda: None)
    calls = _record_shell_execute(monkeypatch, process_handle)
    monkeypatch.setattr(service.win32process, "GetProcessId", lambda handle: 4321)

    assert Desktop.__new__(Desktop).launch_app("Legacy App") == ("", 0, 4321)
    assert calls[-1]["lpFile"] == exe_path
    # No message loop on the calling thread: the launch must complete synchronously.
    assert calls[-1]["fMask"] & service.shellcon.SEE_MASK_FLAG_DDEWAIT


def test_a_refused_launch_is_reported_as_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    exe_path = r"C:\Program Files\Legacy\legacy.exe"
    _use_apps_folder(monkeypatch, _Folder({"Legacy App": exe_path}))

    def refused(**_):
        raise service.pywintypes.error(1260, "ShellExecuteEx", "This program is blocked.")

    monkeypatch.setattr(service.shell, "ShellExecuteEx", refused)

    response, status, pid = Desktop.__new__(Desktop).launch_app("Legacy App")
    assert (status, pid) == (1, 0)
    assert response == "Failed to launch Legacy App: This program is blocked."


def test_a_launched_program_gets_the_home_folder_and_the_repaired_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _use_apps_folder(monkeypatch, _Folder({"Legacy App": r"C:\Legacy\legacy.exe"}))
    names = ("PYTHONHOME", "WINDOWS_MCP_TEST_MISSING", "PATH")
    monkeypatch.setenv("PYTHONHOME", r"C:\server\python")
    monkeypatch.delenv("WINDOWS_MCP_TEST_MISSING", raising=False)
    monkeypatch.setattr(
        service,
        "_prepare_env",
        lambda: {
            **{name: value for name, value in os.environ.items() if name != "PYTHONHOME"},
            "Windows_MCP_Test_Missing": "from the registry",
        },
    )

    def process_environment() -> list[str | None]:
        return [service.win32api.GetEnvironmentVariable(name) for name in names]

    during: list = []

    def shell_execute_ex(**kwargs):
        during.append((kwargs["lpDirectory"], process_environment(), dict(os.environ)))
        raise service.pywintypes.error(1260, "ShellExecuteEx", "This program is blocked.")

    monkeypatch.setattr(service.shell, "ShellExecuteEx", shell_execute_ex)
    before = process_environment()
    own = dict(os.environ)

    assert Desktop.__new__(Desktop).launch_app("Legacy App")[1] == 1

    # The launched program gets the repaired environment; the server keeps its own.
    assert during == [
        (os.path.expanduser("~"), [None, "from the registry", os.environ["PATH"]], own)
    ]
    assert process_environment() == before
    assert before[:2] == [r"C:\server\python", None]


def test_a_damaged_pywin32_cache_does_not_stop_the_server(tmp_path) -> None:
    cache = tmp_path / "gen_py" / f"{sys.version_info.major}.{sys.version_info.minor}"
    cache.mkdir(parents=True)
    (cache / "dicts.dat").write_bytes(b"")

    result = subprocess.run(
        [sys.executable, "-c", "import windows_mcp.desktop.service"],
        env={**os.environ, "TEMP": str(tmp_path), "TMP": str(tmp_path)},
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert (result.returncode, result.stdout) == (0, ""), result.stderr


def test_the_real_appsfolder_is_read_without_powershell() -> None:
    desktop = Desktop.__new__(Desktop)
    apps = desktop._get_apps_folder_display_names()
    app_ids = [app_id for app_id in apps.values() if "\\" not in app_id]

    assert app_ids
    assert desktop._check_app_exists(app_ids[0])
    assert not desktop._check_app_exists("No.Such.App_1!App")
