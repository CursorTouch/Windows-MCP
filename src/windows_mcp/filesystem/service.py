"""
File system service for the Windows MCP server.
Provides structured, safe file operations as an alternative to raw Shell commands.
"""

from collections.abc import Callable, Iterable, Iterator
from contextlib import AbstractContextManager, nullcontext
from datetime import datetime, timedelta
from pathlib import Path
import codecs
import fnmatch
import io
import logging
import re
import secrets
import shutil
import stat
import os
from windows_mcp.desktop.utils import is_elevated

from windows_mcp.filesystem.views import (
    MAX_READ_CHARS,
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
    # Before UTF-16, because its little-endian BOM begins with the one of UTF-16.
    (codecs.BOM_UTF32_LE, 'utf-32'),
    (codecs.BOM_UTF32_BE, 'utf-32'),
    (codecs.BOM_UTF16_LE, 'utf-16'),
    (codecs.BOM_UTF16_BE, 'utf-16'),
)


def _bom_encoding(file_path: Path, encoding: str) -> str:
    """Return the encoding named by the file's BOM when reading as UTF-8, else *encoding*."""
    if codecs.lookup(encoding).name != 'utf-8':
        return encoding
    with open(file_path, 'rb') as f:
        head = f.read(4)
    for bom, bom_encoding in _BOM_ENCODINGS:
        if head.startswith(bom):
            return bom_encoding
    return encoding


# A NUL among this many leading characters marks a file as binary, as it does for Git.
_BINARY_CHECK_CHARS = 8000

# A log can have a block of NULs in it when the PC lost power while it was written. Binary
# files have single NULs and short runs as well.
_NUL_BLOCK = re.compile('\0{16,}')


def _is_binary(head: str) -> bool:
    """Return whether a file is binary, given the decoded characters it starts with.

    Images, archives, Office files and programs have NUL bytes near the start. Text has
    none once it is decoded with the right encoding, UTF-16 included, except that some
    text files, such as the RTF licenses in Windows, end with one, and that a damaged log
    can have a block of them. A PDF may have none, so its signature counts.
    """
    text = _NUL_BLOCK.sub('', head).rstrip('\0')
    return head.startswith('%PDF-') or '\0' in (text or head)


# Codecs that continue a file after its BOM, in the byte order the file already uses.
# They don't write a BOM themselves, so appended text doesn't repeat it.
_BOM_WRITE_ENCODINGS = (
    (codecs.BOM_UTF8, 'utf-8', 'UTF-8 with BOM'),
    (codecs.BOM_UTF32_LE, 'utf-32-le', 'UTF-32'),
    (codecs.BOM_UTF32_BE, 'utf-32-be', 'UTF-32'),
    (codecs.BOM_UTF16_LE, 'utf-16-le', 'UTF-16'),
    (codecs.BOM_UTF16_BE, 'utf-16-be', 'UTF-16'),
)


def _write_encoding(file_path: Path, encoding: str) -> tuple[str, str]:
    """Return the encoding to write *file_path* with, and what to call it if it comes from a BOM.

    That is the encoding the BOM of the existing file names, when writing as UTF-8.
    """
    # open() takes "locale" as well, which codecs.lookup() doesn't know.
    if encoding == 'locale' or codecs.lookup(encoding).name != 'utf-8' or not file_path.is_file():
        return encoding, ''
    with open(file_path, 'rb') as f:
        head = f.read(4)
    for bom, bom_encoding, name in _BOM_WRITE_ENCODINGS:
        if head.startswith(bom):
            return bom_encoding, name
    return encoding, ''


def _uses_lf(file_path: Path) -> bool:
    """Return whether *file_path* is a file with LF line endings, as on Linux and in many Git repos.

    Batch files don't count: cmd.exe can miss labels in one with LF line endings.
    """
    if file_path.suffix.lower() in ('.bat', '.cmd'):
        return False
    try:
        # UTF-16 has to be decoded: 上 (U+4E0A) contains the byte of a line feed. In the other
        # encodings, a line ending is the same byte as in UTF-8.
        encoding = _bom_encoding(file_path, 'utf-8')
        with open(file_path, encoding=encoding, errors='replace', newline='') as f:
            head = f.read(65536)
    except OSError:
        return False
    return '\n' in head and '\r' not in head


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

    shutil.rmtree(str(path), onexc=clear_readonly)


def read_file(path: str, offset: int | None = None, limit: int | None = None, encoding: str | None = None, max_output: int = MAX_READ_CHARS) -> str:
    """Read the contents of a text file, capped so one read cannot flood the context.

    offset (1-based) and limit select lines. Whatever is selected, the returned
    text stops at max_output characters (40,000 by default; 0 disables the cap),
    never more than MAX_READ_SIZE, and the note says where to continue.
    The file is streamed with a capped readline() so a very long line cannot be
    loaded into memory whole.
    """
    file_path = Path(path).resolve()

    if not file_path.exists():
        return f'Error: File not found: {file_path}'
    if not file_path.is_file():
        return f'Error: Path is not a file: {file_path}'
    if limit is not None and limit < 1:
        return 'Error: limit must be at least 1.'
    if offset is not None and offset < 1:
        return 'Error: offset must be at least 1.'

    start_line = offset or 1
    stop_line = start_line + limit - 1 if limit is not None else None
    ranged = offset is not None or limit is not None
    # Even without a cap, one read stays below the size that was always the limit.
    cap = min(max_output, MAX_READ_SIZE) if max_output > 0 else MAX_READ_SIZE
    read_size = MAX_READ_SIZE + 1

    try:
        encoding = _bom_encoding(file_path, encoding or 'utf-8')
        selected: list[str] = []
        used = 0
        total = 0
        truncated = False
        partial_line_no: int | None = None
        next_offset: int | None = None
        line_no = 0
        at_line_start = True

        with open(file_path, 'r', encoding=encoding, errors='replace') as f:
            if _is_binary(f.read(_BINARY_CHECK_CHARS)):
                return (
                    f'Error: Not a text file: {file_path}. It looks binary, such as an image, a '
                    'PDF or an Office document, so read mode cannot show it. Use the PowerShell '
                    'tool instead or, if it is UTF-16 text without a byte order mark, pass '
                    'encoding="utf-16-le" (or "utf-16-be" if that gives wrong characters).'
                )
            f.seek(0)
            # readline() reads MAX_READ_SIZE + 1 characters, so a line longer than
            # the cap (which never exceeds MAX_READ_SIZE) is seen whole in one piece,
            # while a file without line breaks is streamed in pieces rather than
            # loaded whole.
            while piece := f.readline(read_size):
                if at_line_start:
                    line_no += 1
                    total = line_no
                at_line_start = piece.endswith('\n')
                if truncated:
                    # A ranged read keeps walking to count the lines; a plain
                    # read only needs to know whether the next line exists.
                    if not ranged and line_no >= next_offset:
                        break
                    continue
                if line_no < start_line:
                    continue
                if stop_line is not None and line_no > stop_line:
                    continue
                room = cap - used
                if room <= 0:
                    truncated = True
                    next_offset = line_no
                    if not ranged:
                        break
                    continue
                # A line break does not count against the cap, so a line of
                # exactly cap characters plus its newline fits whole.
                line_chars = len(piece) - (1 if piece.endswith('\n') else 0)
                if line_chars > cap and used == 0:
                    # The line itself is longer than the cap and we are at its
                    # start: keep its beginning and let the caller continue at
                    # the next line. In the middle of a page, stop before it
                    # instead so the caller can read it from its start.
                    selected.append(piece[:room])
                    used = cap
                    truncated = True
                    partial_line_no = line_no
                    next_offset = line_no + 1
                    continue
                if line_chars > room:
                    # This line doesn't fit in the remaining room: stop before
                    # it and resume at this line on the next call.
                    truncated = True
                    next_offset = line_no
                    if not ranged:
                        break
                    continue
                selected.append(piece)
                used += len(piece)

        content = ''.join(selected)
        if not selected and not truncated:
            if not ranged:
                return f'File: {file_path}\n'
            requested_end = stop_line if stop_line is not None else start_line
            return (
                f'File: {file_path}\n'
                f'Lines {start_line}-{requested_end} of {total} (no lines in range):\n'
            )
        if truncated:
            if content and not content.endswith('\n'):
                content += '\n'
            hint = (
                ' Raise max_output (0 disables the cap) to read more.'
                if cap < MAX_READ_SIZE
                else ''
            )
            if partial_line_no is not None:
                if total >= next_offset:
                    note = (
                        f'...[truncated at {cap:,} characters; line {partial_line_no} '
                        f'is longer than the cap; continue with offset={next_offset}]{hint}\n'
                    )
                else:
                    note = (
                        f'...[truncated at {cap:,} characters; line {partial_line_no} '
                        f'is longer than the cap]{hint}\n'
                    )
            else:
                note = (
                    f'...[truncated at {cap:,} characters; '
                    f'continue with offset={next_offset}]{hint}\n'
                )
            if ranged:
                last = start_line + len(selected) - 1
                return (
                    f'File: {file_path}\n'
                    f'Lines {start_line}-{last} of {total} '
                    f'(truncated at {cap:,} characters):\n{content}{note}'
                )
            return f'File: {file_path}\n{content}{note}'
        if ranged:
            end = min(stop_line, total) if stop_line is not None else total
            return f'File: {file_path}\nLines {start_line}-{end} of {total}:\n{content}'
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


def write_file(path: str, content: str, append: bool = False, encoding: str | None = None, create_parents: bool = True) -> str:
    """Write or append text content to a file.

    Without an *encoding*, a file with a BOM keeps the encoding the BOM names, and any other
    file is written as UTF-8. An *encoding* converts the file, except when appending as UTF-8.
    """
    file_path = Path(path).resolve()

    try:
        mode = 'a' if append else 'w'
        # Keep to the encoding that the BOM of an existing file names. UTF-8 in a UTF-16 file
        # (what Windows PowerShell's `>` writes) would corrupt it, and Windows PowerShell
        # reads a script that has lost its BOM as ANSI.
        bom_name = ''
        if append or not encoding:
            encoding, bom_name = _write_encoding(file_path, encoding or 'utf-8')
        if bom_name and not append:
            content = '\ufeff' + content.removeprefix('\ufeff')
        # Mode 'w' empties the file on open, before an unknown encoding or a character
        # it cannot represent raises, so find out first with the encoder open() uses.
        io.TextIOWrapper(io.BytesIO(), encoding=encoding).write(content)

        if create_parents:
            file_path.parent.mkdir(parents=True, exist_ok=True)
        newline = '\n' if _uses_lf(file_path) else None
        with open(file_path, mode, encoding=encoding, newline=newline) as f:
            # open() writes the line endings, so only '\n' may go in: CRLF content would be
            # saved as '\r\r\n', or as CRLF in an LF file.
            f.write(content.replace('\r\n', '\n'))

        action = 'Appended to' if append else 'Written to'
        size = file_path.stat().st_size
        kept = f', still {bom_name}' if bom_name and not append else ''
        return f'{action} {file_path} ({size:,} bytes{kept})'
    except PermissionError:
        msg = f'Error: Permission denied: {file_path}'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error writing file: {e}'


def _is_link(path: Path) -> bool:
    """Return whether *path* is a symbolic link or Windows directory junction."""
    return path.is_symlink() or path.is_junction()


def _normalize_preserve_link(path: str) -> Path:
    """Normalize *path* while keeping a trailing symlink or junction unresolved."""
    target = Path(os.path.abspath(path))
    if _is_link(target):
        return target.parent.resolve() / target.name
    return target.resolve()


def _remove_link(path: Path) -> None:
    """Remove a symbolic link or directory junction without touching its target."""
    if path.is_junction():
        path.rmdir()
    else:
        path.unlink()


def _discard(path: Path) -> None:
    """Remove whatever is at *path*, if anything: a link, a directory tree or a file."""
    if _is_link(path):
        _remove_link(path)
    elif path.is_dir():
        _rmtree(path)
    elif path.exists():
        os.chmod(path, stat.S_IWRITE)
        path.unlink()


def _replace(dst: Path, create: Callable[[], object]) -> str:
    """Run *create*, which makes a new *dst*, and only then delete the existing one.

    The existing *dst* is renamed to a sibling meanwhile, and renamed back if *create*
    fails, so a locked source file or a full disk does not cost the caller the old data.

    Returns:
        A note for the tool result if the old data could not be deleted, else ''.
    """
    if dst.is_file() and not os.access(dst, os.W_OK):
        # Renaming ignores the read-only attribute, which protects a file from deletion.
        raise PermissionError(f'Destination is read-only: {dst}')
    old = dst.with_name(f'~{secrets.token_hex(4)}.old')
    try:
        dst.rename(old)
    except PermissionError as error:
        raise RuntimeError(
            f'Nothing was changed: {dst}, or something in it, may be open in another program, '
            f'or you may not have permission to replace it ({error})'
        ) from error
    try:
        create()
    except BaseException as error:
        try:
            _discard(dst)
            old.rename(dst)
        except OSError as restore_error:
            raise RuntimeError(
                f'{error}. The previous {dst} could not be put back ({restore_error}); '
                f'it is kept at {old}'
            ) from error
        raise
    try:
        _discard(old)
    except OSError as error:
        return f'\nWarning: the replaced data could not be fully deleted ({error}); what is left is at {old}'
    return ''


def _kind_mismatch(src: Path, dst: Path, verb: str) -> str | None:
    """Return an error if *dst* exists and only one of *src* and *dst* is a directory.

    An overwrite removes the destination first, so letting a file replace a directory
    would delete everything in it.
    """
    if not dst.exists() or src.is_dir() == dst.is_dir():
        return None
    if dst.is_dir():
        return (
            f'Error: Destination is a directory: {dst}. A file cannot replace a directory; '
            f'to {verb} the file into it, use {dst / src.name} as the destination.'
        )
    return f'Error: Destination is a file: {dst}. A directory cannot replace a file.'


def _copy_tree(src: Path, dst: Path, skipped: list[Path], symlinks: bool = False) -> None:
    """Copy the directory *src* to *dst* without following links in circles.

    Packages of a pnpm workspace that depend on each other link each other through
    junctions, and copytree enters those. A link to a folder that is already being copied
    is left out and added to *skipped*.
    """

    def circular_links(folder: str, _names: list[str]) -> list[str]:
        # The entries of scandir know whether they are links without asking for each file.
        with os.scandir(folder) as entries:
            links = [
                Path(entry.path)
                for entry in entries
                if entry.is_junction() or (not symlinks and entry.is_symlink())
            ]
        if not links:
            return []
        entered = {parent.resolve() for parent in links[0].parents}
        circular = [link for link in links if link.resolve() in entered]
        skipped.extend(circular)
        return [link.name for link in circular]

    shutil.copytree(str(src), str(dst), symlinks=symlinks, ignore=circular_links)


def _skipped_note(skipped: list[Path]) -> str:
    """Name the links that _copy_tree left out."""
    if not skipped:
        return ''
    names = ', '.join(str(link) for link in skipped[:5])
    more = f' and {len(skipped) - 5} more' if len(skipped) > 5 else ''
    return f'\nNot copied, because they link back to a folder they are in: {names}{more}'


def copy_path(source: str, destination: str, overwrite: bool = False) -> str:
    """Copy a file or directory to a new location."""
    src = Path(source).resolve()
    dst = _normalize_preserve_link(destination)
    dst_is_link = _is_link(dst)
    dst_exists = dst_is_link or dst.exists()

    if not src.exists():
        return f'Error: Source not found: {src}'

    if src == dst or dst in src.parents or (src.is_dir() and src in dst.parents):
        return 'Error: Source and destination paths overlap.'

    if error := _kind_mismatch(src, dst, 'copy'):
        return error

    if dst_exists and not overwrite:
        return f'Error: Destination already exists: {dst}. Set overwrite=True to replace.'

    try:
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            note = ''
            if dst_is_link:
                note = _replace(dst, lambda: shutil.copy2(str(src), str(dst)))
            else:
                shutil.copy2(str(src), str(dst))
            return f'Copied file: {src} -> {dst}{note}'
        elif src.is_dir():
            note = ''
            skipped: list[Path] = []
            if dst_exists:
                note = _replace(dst, lambda: _copy_tree(src, dst, skipped))
            else:
                _copy_tree(src, dst, skipped)
            return f'Copied directory: {src} -> {dst}{_skipped_note(skipped)}{note}'
        else:
            return f'Error: Unsupported file type: {src}'
    except PermissionError:
        msg = 'Error: Permission denied.'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error copying: {e}'


def _move_file(src: Path, dst: Path) -> None:
    """Move the file *src* to *dst*, which does not exist, also to another volume.

    Like a rename, this moves a read-only file too, and it leaves no copy at *dst* if *src*
    cannot be removed, for example because another program has it open.
    """
    try:
        os.rename(src, dst)
        return
    except OSError:
        shutil.copy2(src, dst)
    read_only = not src.stat().st_mode & stat.S_IWRITE
    try:
        if read_only:
            os.chmod(src, stat.S_IWRITE)
        src.unlink()
    except OSError:
        _discard(dst)
        if read_only:
            os.chmod(src, stat.S_IREAD)
        raise


def _move_or_copy(src: Path, dst: Path, skipped: list[Path]) -> bool:
    """Move *src* to *dst*, but only copy a directory that cannot be renamed.

    Links that the copy leaves out are added to *skipped*.

    Returns:
        Whether *src* is still there for the caller to remove. Removing a directory can
        stop halfway, and then the copy is the only complete one, so that step must not
        be undone together with the copying.
    """
    if _is_link(src):
        shutil.move(str(src), str(dst))
        return False
    if src.is_file():
        _move_file(src, dst)
        return False
    try:
        os.rename(src, dst)
        return False
    except OSError:
        # Another volume, or a file in it is in use.
        _copy_tree(src, dst, skipped, symlinks=True)
        return True


def move_path(source: str, destination: str, overwrite: bool = False) -> str:
    """Move or rename a file or directory."""
    src = _normalize_preserve_link(source)
    dst = _normalize_preserve_link(destination)
    src_is_link = _is_link(src)
    dst_is_link = _is_link(dst)
    src_exists = src_is_link or src.exists()
    dst_exists = dst_is_link or dst.exists()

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
            src.rename(src.with_name(raw_dst.name))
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
            (src.is_dir() or src.is_junction())
            and (src in dst.parents or link_target in dst.parents)
        )
    ):
        return 'Error: Source and destination paths overlap.'

    if error := _kind_mismatch(src, dst, 'move'):
        return error

    if dst_exists and not overwrite:
        return f'Error: Destination already exists: {dst}. Set overwrite=True to replace.'

    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        copied = False
        skipped: list[Path] = []

        def create() -> None:
            nonlocal copied
            copied = _move_or_copy(src, dst, skipped)

        note = ''
        if dst_exists:
            note = _replace(dst, create)
        else:
            create()
        note = _skipped_note(skipped) + note
        if copied:
            try:
                _rmtree(src)
            except OSError as error:
                # Repeating the move would replace the complete copy with what is left.
                return (
                    f'Error moving: {dst} has the complete copy, but {src} could not be fully '
                    f'removed ({error}). Do not repeat the move; delete what is left of {src}.{note}'
                )
        return f'Moved: {src} -> {dst}{note}'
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

    try:
        if target.is_symlink():
            target.unlink()
            return f'Deleted file: {target}'
        if target.is_junction():
            target.rmdir()
            return f'Deleted directory: {target}'
        if not target.exists():
            return f'Error: Path not found: {target}'
        if target.is_file():
            target.unlink()
            return f'Deleted file: {target}'
        elif target.is_dir():
            if not recursive:
                # Check if directory is empty
                if any(target.iterdir()):
                    return f'Error: Directory is not empty: {target}. Set recursive=True to delete non-empty directories.'
                target.rmdir()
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


def _scandir(folder: Path) -> AbstractContextManager[Iterable[os.DirEntry]]:
    """Return ``os.scandir(folder)``, or no entries for a drive without any.

    An empty drive has not even "." and "..", so Windows finds no file there and scandir
    raises. For a folder that is gone, the error is ERROR_PATH_NOT_FOUND instead.
    """
    try:
        return os.scandir(folder)
    except FileNotFoundError as error:
        if getattr(error, 'winerror', None) == 2:  # ERROR_FILE_NOT_FOUND
            return nullcontext(())
        raise


def _walk(
    root: Path, pattern: str, recursive: bool = True, unreadable: list[Path] | None = None
) -> Iterator[Path]:
    """Yield the entries below *root* that match *pattern*.

    Matches what ``root.rglob(pattern)`` matches (``root.glob(pattern)`` when
    *recursive* is false), but does not descend into directory junctions.
    Path globbing enters junctions, though not symlinks, so a junction that
    points at one of its own ancestors (as packages linking each other in a
    pnpm workspace do) was walked again and again until the path grew too
    long, and every file under it was listed once per round. The junction
    itself is still listed, like a symlink.

    A folder that cannot be read is skipped and, if given, added to *unreadable*.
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
            with _scandir(current) as scan:
                entries = list(scan)
        except OSError:
            if unreadable is not None:
                unreadable.append(current)
            continue
        for entry in entries:
            entry_path = Path(entry.path)
            if entry_path.relative_to(root).full_match(full_pattern):
                yield entry_path
            if _enters(entry):
                pending.append(entry_path)


# A whole drive can have many such folders; a few names show which kind they are.
_MAX_UNREADABLE_NAMES = 5


def _unreadable_note(root: Path, unreadable: list[Path]) -> str:
    """Return a line that names the folders a walk could not read, or '' if there are none."""
    if not unreadable:
        return ''
    names = sorted(str(folder.relative_to(root)) for folder in unreadable)
    listed = ', '.join(names[:_MAX_UNREADABLE_NAMES])
    if len(names) > _MAX_UNREADABLE_NAMES:
        listed += f' and {len(names) - _MAX_UNREADABLE_NAMES} more'
    folders = '1 folder' if len(names) == 1 else f'{len(names)} folders'
    return f'\nNote: {folders} could not be read, so anything inside is missing here: {listed}'


def list_directory(path: str, pattern: str | None = None, recursive: bool = False, show_hidden: bool = False) -> str:
    """List contents of a directory."""
    dir_path = Path(path).resolve()

    if not dir_path.exists():
        return f'Error: Directory not found: {dir_path}'
    if not dir_path.is_dir():
        return f'Error: Path is not a directory: {dir_path}'

    try:
        entries: list[str] = []
        count = 0
        hidden: dict[Path, bool] = {}
        left_out = False
        unreadable: list[Path] = []

        if recursive:
            with _scandir(dir_path):  # The walk skips a folder that raises here.
                pass
            iterator = _walk(dir_path, pattern or '*', unreadable=unreadable)
        else:
            iterator = dir_path.iterdir()

        for entry in sorted(iterator, key=lambda e: (not e.is_dir(), e.name.lower())):
            if pattern and not recursive and not fnmatch.fnmatch(entry.name, pattern):
                continue
            if not show_hidden and _is_hidden_below(dir_path, entry, hidden):
                left_out = True
                continue

            count += 1
            if count > MAX_RESULTS:
                entries.append(f'... (truncated, {MAX_RESULTS}+ items)')
                break

            try:
                size = entry.stat().st_size if entry.is_file() else 0
            except OSError:
                size = 0

            rel = str(entry.relative_to(dir_path)) if recursive else entry.name
            dir_entry = Directory(name=entry.name, is_dir=entry.is_dir(), size=size)
            entries.append(dir_entry.to_string(relative_path=rel))

        if not show_hidden:
            unreadable = [f for f in unreadable if not _is_hidden_below(dir_path, f, hidden)]
        note = _unreadable_note(dir_path, unreadable)

        if not entries:
            filter_msg = f' matching "{pattern}"' if pattern else ''
            if left_out:
                return (
                    f'Directory {dir_path} has no visible entries{filter_msg}, only hidden ones. '
                    f'Set show_hidden=True to list them.{note}'
                )
            return f'Directory {dir_path} is empty{filter_msg}.{note}'

        header = f'Directory: {dir_path}'
        if pattern:
            header += f' (filter: {pattern})'
        return f'{header}\n' + '\n'.join(entries) + note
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

    if not search_root.exists():
        return f'Error: Search path not found: {search_root}'
    if not search_root.is_dir():
        return f'Error: Search path is not a directory: {search_root}'

    try:
        results: list[str] = []
        count = 0
        # Only a pattern such as src/*.py or **/*.py looks into subfolders by itself.
        parts = Path(pattern).parts
        top_only = not recursive and len(parts) == 1 and parts[0] != '**'
        unreadable: list[Path] = []
        with _scandir(search_root):  # Globbing and the walk skip a folder that raises here.
            pass

        if recursive:
            iterator = _walk(search_root, pattern, unreadable=unreadable)
        elif "**" in pattern:
            # A ** in the pattern makes glob recurse too, into junctions as well.
            iterator = _walk(search_root, pattern, recursive=False, unreadable=unreadable)
        else:
            iterator = search_root.glob(pattern)

        for match in sorted(iterator, key=lambda e: e.name.lower()):
            count += 1
            if count > MAX_RESULTS:
                results.append(f'... (truncated, {MAX_RESULTS}+ matches)')
                break

            try:
                size = match.stat().st_size if match.is_file() else 0
            except OSError:
                size = 0

            rel = str(match.relative_to(search_root))
            dir_entry = Directory(name=match.name, is_dir=match.is_dir(), size=size)
            results.append(dir_entry.to_string(relative_path=rel))

        note = _unreadable_note(search_root, unreadable)
        if not results:
            hint = '. Subfolders were not searched. Set recursive=True to include them.' if top_only else ''
            return f'No matches found for "{pattern}" in {search_root}{hint}{note}'

        scope = ', subfolders not searched' if top_only else ''
        return f'Search: "{pattern}" in {search_root} ({min(count, MAX_RESULTS)} matches{scope})\n' + '\n'.join(results) + note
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


def _local_time(timestamp: float) -> datetime:
    """Return *timestamp* as local time, also when it is before 1970.

    Windows refuses to convert those, but a file can have one: an empty date reads as 1601.
    """
    try:
        return datetime.fromtimestamp(timestamp)
    except OSError:
        return datetime.fromtimestamp(0) + timedelta(seconds=timestamp)


def get_file_info(path: str) -> str:
    """Get detailed metadata about a file or directory."""
    target = Path(path).absolute()
    is_link = target.is_symlink() or target.is_junction()
    if not is_link:
        target = target.resolve()

    if not is_link and not target.exists():
        return f'Error: Path not found: {target}'

    try:
        stat = target.lstat() if is_link else target.stat()
        if target.is_symlink():
            file_type = 'Symlink'
        elif target.is_junction():
            file_type = 'Junction'
        else:
            file_type = 'Directory' if target.is_dir() else 'File' if target.is_file() else 'Other'

        file = File(
            path=str(target),
            type=file_type,
            # Windows gives a folder a size too, but only that of its list of names.
            size=None if file_type == 'Directory' else stat.st_size,
            created=_local_time(stat.st_ctime),
            modified=_local_time(stat.st_mtime),
            accessed=_local_time(stat.st_atime),
            read_only=not os.access(target, os.W_OK),
        )

        if target.is_dir():
            try:
                items = list(target.iterdir())
                file.contents_dirs = sum(1 for i in items if i.is_dir())
                file.contents_files = sum(1 for i in items if i.is_file())
            except PermissionError:
                pass

        if target.is_file():
            file.extension = target.suffix or '(none)'

        if is_link:
            file.link_target = _strip_nt_prefix(os.readlink(target))

        return file.to_string()
    except PermissionError:
        msg = f'Error: Permission denied: {target}'
        if not is_elevated():
            msg += "\n\nHINT: This operation may require an elevated (Administrator) terminal."
        return msg
    except Exception as e:
        return f'Error getting file info: {e}'
