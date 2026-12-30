"""App tool for launching applications and managing windows."""

import json
import os
import subprocess
from pathlib import Path
from typing import Literal

from mcp.types import ToolAnnotations
from windows_mcp.desktop.utils import as_int_list as _as_int_list
from windows_mcp.infrastructure import with_analytics
from windows_mcp.powershell.service import _prepare_env
from windows_mcp.tools.filesystem import _resolve_path
from fastmcp import Context


def _as_args(value: list[str] | str | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        args = value
    else:
        args = json.loads(value)
    if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
        raise ValueError("args must be a list of strings")
    return args


def _resolve_executable(executable: str) -> Path:
    path = Path(_resolve_path(executable, os.getcwd(), "executable")).resolve()
    if not path.is_file():
        raise ValueError(f"Executable does not exist: {path}")
    return path


def _resolve_cwd(cwd: str | None) -> Path | None:
    if cwd is None:
        return None
    path = Path(_resolve_path(cwd, os.getcwd(), "cwd")).resolve()
    if not path.is_dir():
        raise ValueError(f"Working directory does not exist: {path}")
    return path


def _launch_executable(
    executable: str,
    args: list[str] | str | None,
    cwd: str | None,
) -> str:
    resolved_executable = _resolve_executable(executable)
    resolved_cwd = _resolve_cwd(cwd)
    resolved_args = _as_args(args)

    process = subprocess.Popen(
        [str(resolved_executable), *resolved_args],
        cwd=str(resolved_cwd) if resolved_cwd is not None else None,
        # As for a PowerShell command: a client may pass only some variables on to the server,
        # and a PYTHONHOME that uv has set for the server breaks every other Python (#350).
        env=_prepare_env(),
        shell=False,
        # A console program gets a window of its own, as from the Start Menu. Otherwise it shares
        # the server's console, which is usually hidden, and writes into the MCP pipes.
        creationflags=subprocess.CREATE_NEW_CONSOLE,
        close_fds=True,
    )
    return json.dumps(
        {
            "pid": process.pid,
            "executable": str(resolved_executable),
            "args": resolved_args,
            "cwd": str(resolved_cwd) if resolved_cwd is not None else None,
        },
        indent=2,
    )


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="App",
        description=(
            "Open, switch to, resize, minimize, maximize, restore or close an application window. Keywords: open, start, launch, program, application, window, focus, resize, minimize, maximize, restore, close. Modes: 'launch' (Start Menu name), 'launch_executable' (executable path plus argv and optional cwd), 'switch' (focus a window), 'resize', 'minimize', 'maximize', 'restore'; without a name the last four act on the active window. For 'close', set name to a window handle or a unique exact title. The app may ask to save changes. Prefer background launches; ask before an action known to take focus from the user, unless they already agreed."
        ),
        annotations=ToolAnnotations(
            title="App",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=True,
        ),
    )
    @with_analytics(get_analytics(), "App-Tool", run_sync_in_thread=False)
    def app_tool(
        mode: Literal[
            "launch",
            "launch_executable",
            "resize",
            "switch",
            "minimize",
            "maximize",
            "restore",
            "close",
        ] = "launch",
        name: str | int | None = None,
        window_loc: list[int] | str | None = None,
        window_size: list[int] | str | None = None,
        executable: str | None = None,
        args: list[str] | str | None = None,
        cwd: str | None = None,
        ctx: Context = None,
    ):
        exact_launch_inputs = (executable, args, cwd)
        if mode != "launch_executable" and any(value is not None for value in exact_launch_inputs):
            raise ValueError('executable, args, and cwd require mode="launch_executable"')

        if mode == "launch_executable":
            if executable is None:
                raise ValueError('executable is required for mode="launch_executable"')
            if name is not None or window_loc is not None or window_size is not None:
                raise ValueError(
                    "name, window_loc, and window_size are not supported for "
                    'mode="launch_executable"'
                )
            return _launch_executable(executable, args, cwd)

        # A window handle or process ID may arrive as a number.
        name = str(name) if isinstance(name, int) else name
        window_loc = _as_int_list(window_loc, "window_loc")
        window_size = _as_int_list(window_size, "window_size")
        if mode in ("minimize", "maximize", "restore", "close") and (window_loc or window_size):
            raise ValueError('window_loc and window_size require mode="resize"')
        return get_desktop().app(mode, name, window_loc, window_size)
