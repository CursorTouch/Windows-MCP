"""FileSystem tool — file and directory operations."""

import json
import os
from typing import Literal

from mcp.types import ToolAnnotations
from windows_mcp.desktop.utils import as_bool as _as_bool
from windows_mcp.infrastructure import with_analytics
from windows_mcp import filesystem
from windows_mcp.filesystem.recycle import recycle_paths
from fastmcp import Context


def _resolve_path(path: str, default_dir: str) -> str:
    """Expand a leading ~ to the home folder; resolve other relative paths from *default_dir*."""
    # Only '~' alone or followed by a separator, as in PowerShell. expanduser() also
    # expands '~name', which would turn '~$report.docx' (an Office lock file) into a
    # '$report.docx' next to the profile folder.
    if path == '~' or path.startswith(('~/', '~\\')):
        path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(default_dir, path)
    return path


def _as_path_list(path: str | list[str]) -> list[str]:
    """Read the recycle path argument as a list of paths.

    Some MCP clients send an array argument as a JSON string, so '["C:\\\\a.txt"]' arrives
    where the schema says ["C:\\\\a.txt"]. A string that is not a JSON array of strings stays one
    path, also a file name that only starts with a bracket such as "[1] notes.txt".
    """
    if isinstance(path, list):
        return path
    if path.lstrip().startswith("["):
        try:
            parsed = json.loads(path)
        except ValueError:
            parsed = None
        if isinstance(parsed, list) and all(isinstance(item, str) for item in parsed):
            return parsed
    return [path]


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name='FileSystem',
        description="Manages file system operations with nine modes: 'read' (read text file contents, optionally from a 1-based line offset for up to limit lines), 'write' (create or overwrite a file, set append=True to append), 'copy' (copy file or directory to destination), 'move' (move or rename file/directory), 'delete' (permanently delete file or directory, set recursive=True for non-empty dirs), 'recycle' (move a file, directory, or list of paths to the Windows Recycle Bin, set recursive=True for non-empty dirs), 'list' (list directory contents with optional pattern filter, set show_hidden=True to include hidden entries), 'search' (find files matching a glob pattern), 'info' (get file/directory metadata like size, dates, type). Relative paths are resolved from the user's Desktop folder. Use absolute paths to access other locations.",
        annotations=ToolAnnotations(
            title="FileSystem",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "FileSystem-Tool")
    def file_system_tool(
        mode: Literal['read', 'write', 'copy', 'move', 'delete', 'recycle', 'list', 'search', 'info'],
        path: str | list[str],
        destination: str | None = None,
        content: str | None = None,
        pattern: str | None = None,
        recursive: bool | str = False,
        append: bool | str = False,
        overwrite: bool | str = False,
        offset: int | None = None,
        limit: int | None = None,
        encoding: str = 'utf-8',
        show_hidden: bool | str = False,
        ctx: Context = None,
    ) -> str:
        try:
            from platformdirs import user_desktop_dir
            default_dir = user_desktop_dir()
            if mode == 'recycle':
                paths = _as_path_list(path)
                if not paths or any(not item.strip() for item in paths):
                    return 'Error: Supply at least one non-empty path.'
                return recycle_paths(
                    [
                        item if os.path.splitdrive(item)[0] else _resolve_path(item, default_dir)
                        for item in paths
                    ],
                    recursive=_as_bool(recursive, 'recursive'),
                )
            if isinstance(path, list):
                return 'Error: A list of paths is only supported by recycle mode.'
            path = _resolve_path(path, default_dir)
            if destination:
                destination = _resolve_path(destination, default_dir)

            recursive = _as_bool(recursive, 'recursive')
            append = _as_bool(append, 'append')
            overwrite = _as_bool(overwrite, 'overwrite')
            show_hidden = _as_bool(show_hidden, 'show_hidden')

            match mode:
                case 'read':
                    return filesystem.read_file(path, offset=offset, limit=limit, encoding=encoding)
                case 'write':
                    if content is None:
                        return 'Error: content parameter is required for write mode.'
                    return filesystem.write_file(path, content, append=append, encoding=encoding)
                case 'copy':
                    if destination is None:
                        return 'Error: destination parameter is required for copy mode.'
                    return filesystem.copy_path(path, destination, overwrite=overwrite)
                case 'move':
                    if destination is None:
                        return 'Error: destination parameter is required for move mode.'
                    return filesystem.move_path(path, destination, overwrite=overwrite)
                case 'delete':
                    return filesystem.delete_path(path, recursive=recursive)
                case 'list':
                    return filesystem.list_directory(path, pattern=pattern, recursive=recursive, show_hidden=show_hidden)
                case 'search':
                    if pattern is None:
                        return 'Error: pattern parameter is required for search mode.'
                    return filesystem.search_files(path, pattern, recursive=recursive)
                case 'info':
                    return filesystem.get_file_info(path)
                case _:
                    return f'Error: Unknown mode "{mode}". Use: read, write, copy, move, delete, recycle, list, search, info.'
        except Exception:
            raise
