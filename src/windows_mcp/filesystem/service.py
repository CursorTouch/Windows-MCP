"""
File system service for the Windows MCP server.
Provides structured, safe file operations as an alternative to raw Shell commands.
"""

from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
import codecs
import fnmatch
import logging
import shutil
import stat
import os
from windows_mcp.desktop.utils import is_elevated

from windows_mcp.filesystem.views import (
    MAX_READ_SIZE,
    MAX_RESULTS,
    File,
    Directory,
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Windows tools write byte order marks: Windows PowerShell's `>` and `reg export`
# write UTF-16 LE, and Notepad and `Out-File -Encoding utf8` write UTF-8 with a BOM.
_BOM_ENCODINGS = (
    (codecs.BOM_UTF8, 'utf-8-sig'),
    (codecs.BOM_UTF16_LE, 'utf-16'),
    (codecs.BOM_UTF16_BE, 'utf-16'),
)


def _bom_encoding(file_path: Path, encoding: str) -> str:
    """Return the encoding named by the file's BOM when reading as UTF-8, else *encoding*."""
    if codecs.lookup(encoding).name != 'utf-8':
        return encoding
    with open(file_path, 'rb') as f:
        head = f.read(3)
    for bom, bom_encoding in _BOM_ENCODINGS:
        if head.startswith(bom):
            return bom_encoding
    return encoding


# Codecs that continue a file after its BOM: appended text must not repeat the
# BOM, and must keep the byte order the file already uses.
_BOM_APPEND_ENCODINGS = (
    (codecs.BOM_UTF8, 'utf-8'),
    (codecs.BOM_UTF16_LE, 'utf-16-le'),
    (codecs.BOM_UTF16_BE, 'utf-16-be'),
)


def _append_encoding(file_path: Path, encoding: str) -> str:
    """Return the encoding to append to *file_path* with: its BOM's, when appending as UTF-8."""
    if codecs.lookup(encoding).name != 'utf-8' or not file_path.is_file():
        return encoding
    with open(file_path, 'rb') as f:
        head = f.read(3)
    for bom, bom_encoding in _BOM_APPEND_ENCODINGS:
        if head.startswith(bom):
            return bom_encoding
    return encoding


# Windows refuses a path of MAX_PATH (260) characters or more, or 248 for a
# directory it creates, unless LongPathsEnabled is set, and it is off by default.
# The \\?\ form has no limit, but it skips the name rules Windows applies to
# other paths, so a path takes it only when it is that long, or when an
# operation reaches the entries below it, whose paths can be.
_LONG_PATH = 248


def _os_path(path: Path, tree: bool = False) -> Path:
    """Return *path* in the form to hand to Windows: ``\\\\?\\`` when it is long.

    Messages keep showing *path*. The path is normalized first, as Windows does
    for other paths (``..``, ``/``, a trailing dot or space), because the
    ``\\\\?\\`` form takes every character literally.

    Args:
        path: An absolute path.
        tree: Use the ``\\\\?\\`` form whatever the length, for a walk, copy or
            delete that goes below *path*.
    """
    text = str(path)
    if text.startswith(('\\\\?\\', '\\\\.\\')) or (not tree and len(text) < _LONG_PATH):
        return path
    text = os.path.abspath(text)
    if text.startswith('\\\\.\\'):  # a device name such as NUL
        return Path(text)
    if text.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + text[2:])
    return Path('\\\\?\\' + text)


def _rmtree(path: Path) -> None:
    """Remove a directory tree, including read-only entries, as `rd /s` does.

    Git marks the files under .git/objects read-only, so a plain rmtree cannot
    delete a cloned repository on Windows.
    """
    def clear_readonly(func, entry, exc):
        if not isinstance(exc, PermissionError):
            raise exc
        os.chmod(entry, stat.S_IWRITE)
        func(entry)

    shutil.rmtree(_os_path(path, tree=True), onexc=clear_readonly)


def read_file(path: str, offset: int | None = None, limit: int | None = None, encoding: str = 'utf-8') -> str:
    """Read the contents of a text file."""
    file_path = Path(path).resolve()
    os_file = _os_path(file_path)

    if not os_file.exists():
        return f'Error: File not found: {file_path}'
    if not os_file.is_file():
        return f'Error: Path is not a file: {file_path}'
    if limit is not None and limit < 1:
        return 'Error: limit must be at least 1.'
    if offset is not None and offset < 1:
        return 'Error: offset must be at least 1.'
    if offset is None and limit is None and os_file.stat().st_size > MAX_READ_SIZE:
        return f'Error: File too large ({os_file.stat().st_size:,} bytes). Maximum is {MAX_READ_SIZE:,} bytes. Use offset/limit parameters or the PowerShell tool for large files.'

    try:
        encoding = _bom_encoding(os_file, encoding)
        with open(os_file, 'r', encoding=encoding, errors='replace') as f:
            if offset is not None or limit is not None:
                start = (offset or 1) - 1  # Convert 1-based to 0-based
                end = start + limit if limit is not None else float('inf')
                selected = []
                size = 0
                total = 0
                at_line_start = True
                # Stream the file instead of loading it, so ranges of files over MAX_READ_SIZE
                # work. readline() is capped, so a very long line is read in pieces.
                while piece := f.readline(MAX_READ_SIZE):
                    if at_line_start:
                        total += 1
                    at_line_start = piece.endswith('\n')
                    if start < total <= end:
                        size += len(piece)
                        if size > MAX_READ_SIZE:
                            return f'Error: The requested lines add up to more than {MAX_READ_SIZE:,} characters. Use a smaller limit or the PowerShell tool.'
                        selected.append(piece)
                content = ''.join(selected)
                return f'File: {file_path}\nLines {start + 1}-{min(end, total)} of {total}:\n{content}'
            else:
                content = f.read()
                return f'File: {file_path}\n{content}'
    except UnicodeDecodeError:
        return f'Error: Unable to read file as text with encoding "{encoding}". File may be binary.'
    except PermissionError:
        msg = f'Error: Permission denied: {file_path}'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error reading file: {e}'


def write_file(path: str, content: str, append: bool = False, encoding: str = 'utf-8', create_parents: bool = True) -> str:
    """Write or append text content to a file."""
    file_path = Path(path).resolve()
    os_file = _os_path(file_path)

    try:
        if create_parents:
            os_file.parent.mkdir(parents=True, exist_ok=True)

        mode = 'a' if append else 'w'
        if append:
            # Appending UTF-8 to a UTF-16 file (what Windows PowerShell's `>` writes)
            # would corrupt it, so continue in the encoding its BOM names.
            encoding = _append_encoding(os_file, encoding)
        with open(os_file, mode, encoding=encoding) as f:
            # Text mode turns '\n' into '\r\n', so CRLF content would be saved as '\r\r\n'.
            f.write(content.replace('\r\n', '\n'))

        action = 'Appended to' if append else 'Written to'
        size = os_file.stat().st_size
        return f'{action} {file_path} ({size:,} bytes)'
    except PermissionError:
        msg = f'Error: Permission denied: {file_path}'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error writing file: {e}'


def _is_link(path: Path) -> bool:
    """Return whether *path* is a symbolic link or Windows directory junction."""
    os_path = _os_path(path)
    return os_path.is_symlink() or os_path.is_junction()


def _normalize_preserve_link(path: str) -> Path:
    """Normalize *path* while keeping a trailing symlink or junction unresolved."""
    target = Path(os.path.abspath(path))
    if _is_link(target):
        return target.parent.resolve() / target.name
    return target.resolve()


def _remove_link(path: Path) -> None:
    """Remove a symbolic link or directory junction without touching its target."""
    os_path = _os_path(path)
    if os_path.is_junction():
        os_path.rmdir()
    else:
        os_path.unlink()


def _kind_mismatch(src: Path, dst: Path, verb: str) -> str | None:
    """Return an error if *dst* exists and only one of *src* and *dst* is a directory.

    An overwrite removes the destination first, so letting a file replace a directory
    would delete everything in it.
    """
    os_src, os_dst = _os_path(src), _os_path(dst)
    if not os_dst.exists() or os_src.is_dir() == os_dst.is_dir():
        return None
    if os_dst.is_dir():
        return (
            f'Error: Destination is a directory: {dst}. A file cannot replace a directory; '
            f'to {verb} the file into it, use {dst / src.name} as the destination.'
        )
    return f'Error: Destination is a file: {dst}. A directory cannot replace a file.'


def copy_path(source: str, destination: str, overwrite: bool = False) -> str:
    """Copy a file or directory to a new location."""
    src = Path(source).resolve()
    dst = _normalize_preserve_link(destination)
    os_src, os_dst = _os_path(src), _os_path(dst)
    dst_is_link = _is_link(dst)
    dst_exists = dst_is_link or os_dst.exists()

    if not os_src.exists():
        return f'Error: Source not found: {src}'

    if src == dst or dst in src.parents or (os_src.is_dir() and src in dst.parents):
        return 'Error: Source and destination paths overlap.'

    if error := _kind_mismatch(src, dst, 'copy'):
        return error

    if dst_exists and not overwrite:
        return f'Error: Destination already exists: {dst}. Set overwrite=True to replace.'

    try:
        if os_src.is_file():
            os_dst.parent.mkdir(parents=True, exist_ok=True)
            if dst_is_link and overwrite:
                _remove_link(dst)
            shutil.copy2(os_src, os_dst)
            return f'Copied file: {src} -> {dst}'
        elif os_src.is_dir():
            if dst_exists and overwrite:
                if dst_is_link:
                    _remove_link(dst)
                else:
                    _rmtree(dst)
            shutil.copytree(_os_path(src, tree=True), _os_path(dst, tree=True))
            return f'Copied directory: {src} -> {dst}'
        else:
            return f'Error: Unsupported file type: {src}'
    except PermissionError:
        msg = 'Error: Permission denied.'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error copying: {e}'


def move_path(source: str, destination: str, overwrite: bool = False) -> str:
    """Move or rename a file or directory."""
    src = _normalize_preserve_link(source)
    dst = _normalize_preserve_link(destination)
    os_src, os_dst = _os_path(src), _os_path(dst)
    src_is_link = _is_link(src)
    dst_is_link = _is_link(dst)
    src_exists = src_is_link or os_src.exists()
    dst_exists = dst_is_link or os_dst.exists()

    if not src_exists:
        return f'Error: Source not found: {src}'

    # On a case-insensitive file system, renaming 'a.txt' to 'A.txt' resolves to the source.
    raw_dst = Path(os.path.abspath(destination))
    if (
        src == dst
        and raw_dst.name != src.name
        and raw_dst.name.casefold() == src.name.casefold()
        and raw_dst.parent.resolve() == src.parent
    ):
        try:
            os_src.rename(_os_path(src.with_name(raw_dst.name)))
            return f'Moved: {src} -> {src.with_name(raw_dst.name)}'
        except Exception as e:
            return f'Error moving: {e}'

    link_target = src.resolve() if src_is_link else src
    if (
        src == dst
        or dst in src.parents
        or dst == link_target
        or dst in link_target.parents
        or (
            (os_src.is_dir() or os_src.is_junction())
            and (src in dst.parents or link_target in dst.parents)
        )
    ):
        return 'Error: Source and destination paths overlap.'

    if error := _kind_mismatch(src, dst, 'move'):
        return error

    if dst_exists and not overwrite:
        return f'Error: Destination already exists: {dst}. Set overwrite=True to replace.'

    try:
        os_dst.parent.mkdir(parents=True, exist_ok=True)
        if dst_exists and overwrite:
            if dst_is_link:
                _remove_link(dst)
            elif os_dst.is_dir():
                _rmtree(dst)
            else:
                os_dst.unlink()
        # A move to another drive copies the tree, so the paths below it count too.
        shutil.move(_os_path(src, tree=True), _os_path(dst, tree=True))
        return f'Moved: {src} -> {dst}'
    except PermissionError:
        msg = 'Error: Permission denied.'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error moving: {e}'


def delete_path(path: str, recursive: bool = False) -> str:
    """Delete a file or directory, removing links without following their targets."""
    target = Path(path).absolute()
    os_target = _os_path(target)

    try:
        if os_target.is_symlink():
            os_target.unlink()
            return f'Deleted file: {target}'
        if os_target.is_junction():
            os_target.rmdir()
            return f'Deleted directory: {target}'
        if not os_target.exists():
            return f'Error: Path not found: {target}'
        if os_target.is_file():
            os_target.unlink()
            return f'Deleted file: {target}'
        elif os_target.is_dir():
            if not recursive:
                # Check if directory is empty
                if any(os_target.iterdir()):
                    return f'Error: Directory is not empty: {target}. Set recursive=True to delete non-empty directories.'
                os_target.rmdir()
            else:
                _rmtree(target)
            return f'Deleted directory: {target}'
        else:
            return f'Error: Unsupported file type: {target}'
    except PermissionError:
        msg = f'Error: Permission denied: {target}'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error deleting: {e}'


def _is_hidden(path: Path) -> bool:
    """Return whether *path* has a dot name or the Windows hidden attribute.

    Windows hides desktop.ini, AppData and NTUSER.DAT with the attribute, not a dot name.
    lstat() reads a junction's own attribute, so the hidden legacy junctions in a profile
    folder, such as My Documents, count as hidden although their targets are not.
    """
    if path.name.startswith('.'):
        return True
    try:
        return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_HIDDEN)
    except OSError:
        return False


def _is_hidden_below(root: Path, entry: Path, cache: dict[Path, bool]) -> bool:
    """Return whether *entry* or a directory between *root* and *entry* is hidden.

    *root* itself is not checked, so a hidden directory can still be listed explicitly.
    """
    path = root
    for part in entry.relative_to(root).parts:
        path = path / part
        if path not in cache:
            cache[path] = _is_hidden(path)
        if cache[path]:
            return True
    return False


def _enters(entry: os.DirEntry) -> bool:
    """Whether a recursive walk goes into *entry*.

    Directories do; symlinks and junctions do not. A volume mounted into a
    folder is a junction too, but its target is a volume, not a folder that
    can lead back to an ancestor, so the walk goes into it.
    """
    try:
        if not entry.is_dir(follow_symlinks=False):
            return False
        if not entry.is_junction():
            return True
        return os.readlink(entry.path).lower().startswith("\\\\?\\volume{")
    except OSError:
        return False


def _walk(root: Path, pattern: str, recursive: bool = True) -> Iterator[Path]:
    """Yield the entries below *root* that match *pattern*.

    Matches what ``root.rglob(pattern)`` matches (``root.glob(pattern)`` when
    *recursive* is false), but does not descend into directory junctions.
    Path globbing enters junctions, though not symlinks, so a junction that
    points at one of its own ancestors (as packages linking each other in a
    pnpm workspace do) was walked again and again until the path grew too
    long, and every file under it was listed once per round. The junction
    itself is still listed, like a symlink.
    """
    pattern_path = Path(pattern)
    if (
        not pattern
        or pattern.endswith(("/", "\\"))
        or pattern_path.anchor
        or ".." in pattern_path.parts
    ):
        # Globbing gives these a meaning of its own (directories only, parents,
        # an error for an absolute pattern); keep it.
        yield from root.rglob(pattern) if recursive else root.glob(pattern)
        return
    full_pattern = f"**/{pattern}" if recursive else pattern
    if all(part == "**" for part in pattern_path.parts):
        # A pattern of only ** also matches the root itself.
        yield root
    pending = [root]
    while pending:
        current = pending.pop()
        try:
            with os.scandir(current) as scan:
                entries = list(scan)
        except OSError:
            continue
        for entry in entries:
            entry_path = Path(entry.path)
            if entry_path.relative_to(root).full_match(full_pattern):
                yield entry_path
            if _enters(entry):
                pending.append(entry_path)


def list_directory(path: str, pattern: str | None = None, recursive: bool = False, show_hidden: bool = False) -> str:
    """List contents of a directory."""
    dir_path = Path(path).resolve()
    os_dir = _os_path(dir_path, tree=True)

    if not os_dir.exists():
        return f'Error: Directory not found: {dir_path}'
    if not os_dir.is_dir():
        return f'Error: Path is not a directory: {dir_path}'

    try:
        entries: list[str] = []
        count = 0
        hidden: dict[Path, bool] = {}

        if recursive:
            iterator = _walk(os_dir, pattern or '*')
        else:
            iterator = os_dir.iterdir()

        for entry in sorted(iterator, key=lambda e: (not e.is_dir(), e.name.lower())):
            if pattern and not recursive and not fnmatch.fnmatch(entry.name, pattern):
                continue
            if not show_hidden and _is_hidden_below(os_dir, entry, hidden):
                continue

            count += 1
            if count > MAX_RESULTS:
                entries.append(f'... (truncated, {MAX_RESULTS}+ items)')
                break

            try:
                size = entry.stat().st_size if entry.is_file() else 0
            except OSError:
                size = 0

            rel = str(entry.relative_to(os_dir)) if recursive else entry.name
            dir_entry = Directory(name=entry.name, is_dir=entry.is_dir(), size=size)
            entries.append(dir_entry.to_string(relative_path=rel))

        if not entries:
            filter_msg = f' matching "{pattern}"' if pattern else ''
            return f'Directory {dir_path} is empty{filter_msg}.'

        header = f'Directory: {dir_path}'
        if pattern:
            header += f' (filter: {pattern})'
        return f'{header}\n' + '\n'.join(entries)
    except PermissionError:
        msg = f'Error: Permission denied: {dir_path}'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error listing directory: {e}'


def search_files(path: str, pattern: str, recursive: bool = True) -> str:
    """Search for files matching a glob pattern."""
    search_root = Path(path).resolve()
    os_root = _os_path(search_root, tree=True)

    if not os_root.exists():
        return f'Error: Search path not found: {search_root}'
    if not os_root.is_dir():
        return f'Error: Search path is not a directory: {search_root}'

    try:
        results: list[str] = []
        count = 0

        if recursive:
            iterator = _walk(os_root, pattern)
        elif "**" in pattern:
            # A ** in the pattern makes glob recurse too, into junctions as well.
            iterator = _walk(os_root, pattern, recursive=False)
        else:
            iterator = os_root.glob(pattern)

        for match in sorted(iterator, key=lambda e: e.name.lower()):
            count += 1
            if count > MAX_RESULTS:
                results.append(f'... (truncated, {MAX_RESULTS}+ matches)')
                break

            try:
                size = match.stat().st_size if match.is_file() else 0
            except OSError:
                size = 0

            rel = str(match.relative_to(os_root))
            dir_entry = Directory(name=match.name, is_dir=match.is_dir(), size=size)
            results.append(dir_entry.to_string(relative_path=rel))

        if not results:
            return f'No matches found for "{pattern}" in {search_root}'

        return f'Search: "{pattern}" in {search_root} ({min(count, MAX_RESULTS)} matches)\n' + '\n'.join(results)
    except PermissionError:
        msg = f'Error: Permission denied: {search_root}'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error searching: {e}'


def _strip_nt_prefix(path: str) -> str:
    """Drop the ``\\\\?\\`` prefix that ``os.readlink`` keeps on absolute targets."""
    if path.startswith('\\\\?\\UNC\\'):
        return '\\\\' + path[8:]
    if path.startswith('\\\\?\\'):
        return path[4:]
    return path


def get_file_info(path: str) -> str:
    """Get detailed metadata about a file or directory."""
    target = Path(path).absolute()
    is_link = _is_link(target)
    if not is_link:
        target = target.resolve()
    os_target = _os_path(target)

    if not is_link and not os_target.exists():
        return f'Error: Path not found: {target}'

    try:
        stat = os_target.lstat() if is_link else os_target.stat()
        if os_target.is_symlink():
            file_type = 'Symlink'
        elif os_target.is_junction():
            file_type = 'Junction'
        else:
            file_type = 'Directory' if os_target.is_dir() else 'File' if os_target.is_file() else 'Other'

        file = File(
            path=str(target),
            type=file_type,
            size=stat.st_size,
            created=datetime.fromtimestamp(stat.st_ctime),
            modified=datetime.fromtimestamp(stat.st_mtime),
            accessed=datetime.fromtimestamp(stat.st_atime),
            read_only=not os.access(os_target, os.W_OK),
        )

        if os_target.is_dir():
            try:
                items = list(_os_path(target, tree=True).iterdir())
                file.contents_dirs = sum(1 for i in items if i.is_dir())
                file.contents_files = sum(1 for i in items if i.is_file())
            except PermissionError:
                pass

        if os_target.is_file():
            file.extension = target.suffix or '(none)'

        if is_link:
            file.link_target = _strip_nt_prefix(os.readlink(os_target))

        return file.to_string()
    except PermissionError:
        msg = f'Error: Permission denied: {target}'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error getting file info: {e}'
