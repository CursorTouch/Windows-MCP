"""Desktop utilities. Input sanitization and text processing helpers."""

import json
import os
import re
import unicodedata
from collections.abc import Container, Iterable

import pywintypes
from win32com.shell import shell

__all__ = [
    "resolve_known_folder_guid_path",
    "remove_private_use_chars",
    "normalize_text",
    "normalize_window_title",
    "repair_surrogates",
    "is_elevated",
    "as_bool",
    "as_int_list",
    "find_app_name",
    "find_window_title",
    "is_program_file",
]


def as_bool(value: bool | str, name: str) -> bool:
    """Parse a tool argument declared as ``boolean | string`` into a bool.

    Claude Desktop strips anyOf schemas, so a caller may send "true" where the
    schema says true. Only the two literals are accepted: anything else raises
    rather than defaulting to false, so a typo or a plausible-looking "yes"
    cannot silently turn a requested action into a no-op.

    Args:
        value: The raw argument value.
        name: Parameter name, used in the error message.

    Returns:
        The parsed boolean.

    Raises:
        ValueError: If *value* is neither a bool nor "true"/"false".
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().casefold()
        if normalized == "true":
            return True
        if normalized == "false":
            return False
    raise ValueError(f"{name} must be true or false")


def as_int_list(value: list[int] | str | None, name: str) -> list[int] | None:
    """Parse a tool argument declared as ``array | string`` into a list of ints.

    Some MCP clients strip anyOf schemas, so a caller may send "[0, 1]" where
    the schema says [0, 1]. A string must hold a JSON array of integers:
    anything else raises rather than reaching the tool as a string, a number
    or a list of other values. JSON true and false do not count as integers
    here.

    Args:
        value: The raw argument value.
        name: Parameter name, used in the error message.

    Returns:
        The list, or None when the argument was omitted.

    Raises:
        ValueError: If *value* is a string that is not a JSON array of integers.
    """
    if value is None or isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except ValueError:
            parsed = None
        if isinstance(parsed, list) and all(type(item) is int for item in parsed):
            return parsed
    raise ValueError(f"{name} must be a JSON array of integers")


def is_elevated() -> bool:
    """Check if the current process has administrative privileges."""
    import ctypes
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except (AttributeError, Exception):
        # Not on Windows or Win32 API unavailable
        return False


_GUID_PATH_RE = re.compile(r"^\{([0-9A-Fa-f-]{36})}(?:\\(.*))?$")


def resolve_known_folder_guid_path(path_text: str) -> str:
    """Resolve a Windows Known Folder GUID path to an absolute filesystem path.

    Some Start Menu shortcuts store their target as a GUID-based path such as
    ``{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\msinfo32.exe``,
    where the leading ``{...}`` is a Known Folder ID (e.g. the Windows directory).
    ``Start-Process`` cannot launch these paths directly, so this function calls
    ``SHGetKnownFolderPath`` to resolve the GUID to its actual location.

    Args:
        path_text: A raw path string, possibly prefixed with a Known Folder GUID.

    Returns:
        The resolved absolute path if the GUID is valid, or *path_text* unchanged
        if it does not match the ``{GUID}\\...`` pattern or the GUID is unrecognised.
    """
    m = _GUID_PATH_RE.match(path_text)
    if not m:
        return path_text

    guid_text = "{" + m.group(1) + "}"
    rest = m.group(2)
    try:
        folder_id = pywintypes.IID(guid_text)
        base = shell.SHGetKnownFolderPath(folder_id, 0, 0)
    except Exception:
        # If the GUID is not a known folder id, just return the original text
        return path_text

    return base if not rest else os.path.join(base, rest)


# Program file names and old names that callers use, and the names they stand for.
_PROGRAM_FILES = {
    "calc": "calculator",
    "cmd": "command prompt",
    "mspaint": "paint",
    "powerpnt": "powerpoint",
    "taskmgr": "task manager",
    "windows explorer": "file explorer",
    "winword": "word",
}
_COMPANIES = ("adobe", "google", "microsoft")
# Many programs bring a file with such a name, or run in it, so it doesn't tell whose window it is.
_SHARED_FILES = {
    *("electron", "java", "javaw", "node", "python", "pythonw"),
    *("helper", "installer", "launcher", "setup", "update", "updater"),
}


def _app_words(name: str) -> list[str]:
    # Case and accents don't count: "komut istemi" is "Komut İstemi".
    plain = unicodedata.normalize("NFD", name.casefold()).replace("ı", "i")
    plain = re.sub(r"[\u0300-\u036f]", "", plain)
    # "+" and "#" belong to the word: Notepad++ is not Notepad. So do Hindi or Thai vowel signs.
    return "".join(
        char if char.isalnum() or char in "+#" or unicodedata.category(char)[0] == "M" else " "
        for char in plain
    ).split()


def _has_words(words: list[str], wanted: list[str]) -> bool:
    # Chinese and Japanese put no spaces between words, so look inside a word there.
    if all(w in words or (not w.isascii() and any(w in word for word in words)) for w in wanted):
        return True
    # "Power Point" is "PowerPoint", and "7zip" is "7-Zip File Manager".
    joined = "".join(wanted)
    ends = range(1, len(words) + 1)
    return any("".join(words[start:end]) == joined for end in ends for start in range(end))


def find_app_name(name: str, app_names: Iterable[str]) -> str | None:
    """Find the Start menu entry that *name* means, or None when there is none.

    Every word of one name has to be in the other: "Photoshop" is "Adobe Photoshop
    2026" and "Discord Canary" is "Discord". A similarity score is not enough, because
    the best score still belongs to some other program when the one asked for is
    not installed.

    Args:
        name: The name the caller asked for.
        app_names: The names in the Start menu, in lower case.

    Returns:
        The matching entry of *app_names*, or None.
    """
    wanted = ["microsoft" if word == "ms" else word for word in _app_words(name)]
    if not wanted:
        return None
    apps = {app: _app_words(app) for app in app_names}

    program = _PROGRAM_FILES.get(" ".join(wanted).removesuffix(" exe"))
    if program in apps:
        return program

    found = [app for app, words in apps.items() if _has_words(words, wanted)]
    if not found:
        # "Chrome browser" and "chrome.exe" are "Google Chrome", but "Windows App" is a program.
        rest = [word for word in wanted if word not in ("app", "browser", "exe")]
        if not set(rest) <= {*_COMPANIES, "windows"}:
            wanted = rest
            found = [app for app, words in apps.items() if _has_words(words, wanted)]
    if not found and wanted[0] == "microsoft" and len(wanted) > 1:
        # The Office apps are listed without "Microsoft", e.g. "Outlook (classic)".
        wanted = wanted[1:]
        found = [app for app, words in apps.items() if words[: len(wanted)] == wanted]
    if found:
        # The name itself first, then "Google Chrome" before "Chrome Remote Desktop", then
        # "Visual Studio 2026" before "Microsoft Visual Studio Installer", then "Windows
        # PowerShell" before "Developer PowerShell for VS 2022".
        return min(
            found,
            key=lambda app: (
                apps[app] != wanted,
                apps[app][0] not in _COMPANIES or apps[app][1:] != wanted,
                apps[app][: len(wanted)] != wanted,
                apps[app][0] != "windows" or apps[app][1:] != wanted,
            ),
        )

    for app, words in apps.items():
        # "VS Code" and "VSCode" for "Visual Studio Code"
        if len(words) > 1 and "".join(wanted) == "".join(w[0] for w in words[:-1]) + words[-1]:
            return app

    return max(
        (app for app, words in apps.items() if words and set(words) <= set(wanted)),
        key=len,
        default=None,
    )


# "Report 1 - Word", "Chat | Microsoft Teams". Firefox puts a long dash before its name.
_TITLE_SEPARATOR_RE = re.compile(r"\s[-\u2013\u2014|]\s")
# "(3) WhatsApp" and "45% complete" change while the window stays the same.
_TITLE_COUNTER_RE = re.compile(r"^\W*\(\d+\+?\)|\d+\s?%")


def _title_parts(title: str) -> list[list[str]]:
    steady = _TITLE_COUNTER_RE.sub(" ", title)
    return [_app_words(part) for part in _TITLE_SEPARATOR_RE.split(steady)]


def _plain_words(name: str) -> list[str]:
    # "Chrome browser" and "chrome.exe" are "Google Chrome", and "calc" is "Calculator".
    words = ["microsoft" if word == "ms" else word for word in _app_words(name)]
    plain = " ".join(word for word in words if word not in ("app", "browser", "exe", "window"))
    return _PROGRAM_FILES.get(plain, plain).split()


def _program_words(name: str) -> list[str]:
    # The titles of Word end with "Word", not "Microsoft Word", and "WhatsApp Desktop" and
    # "Excel 2021" are only "WhatsApp" and "Excel" there.
    words = _plain_words(name)
    program = words[1:] if words[:1] in (["microsoft"], ["windows"]) else words
    while len(program) > 1 and (program[-1] == "desktop" or program[-1].isdigit()):
        program = program[:-1]
    return program


def is_program_file(file_name: str, name: str) -> bool:
    """Tell whether *file_name* is the file of the program *name*, e.g. "obs64.exe" of OBS."""
    program = _program_words(re.sub(r"\d*\.exe$", "", file_name.casefold()))
    wanted = _program_words(name)
    if len(wanted) > 1 and wanted[0] in _COMPANIES:
        wanted = wanted[1:]
    return bool(program) and "".join(program) == "".join(wanted)


def is_shared_file(file_name: str) -> bool:
    """Tell whether many programs have a file called *file_name*, such as "Update.exe"."""
    return "".join(_program_words(re.sub(r"\d*\.exe$", "", file_name.casefold()))) in _SHARED_FILES


def find_window_title(
    name: str,
    titles: Iterable[str],
    browser_titles: Container[str] = (),
    program_only: bool = False,
) -> str | None:
    """Find the window title that *name* means, or None when there is none.

    A title is often a document or a page and then the program: "Report 1 - Word". So the
    windows of a program are those that end with its name, and other windows only count when
    every word of *name* is in the title. As in find_app_name, a similarity score is not
    enough: "Report 1 - Word" and "Report 2 - Word" are nearly the same text.

    Args:
        name: The program or the window title that the caller asked for.
        titles: The titles of the open windows, front first. The front one wins a tie.
        browser_titles: Those of *titles* that belong to a browser.
        program_only: Leave out windows that only have *name* somewhere in the title, such
            as a web page about the program.

    Returns:
        The matching entry of *titles*, or None.
    """
    text = normalize_window_title(name)
    plain_titles = {title: normalize_window_title(title) for title in titles}
    for title, plain_title in plain_titles.items():
        if text and plain_title == text:
            return title

    words = {title: _app_words(plain_title) for title, plain_title in plain_titles.items()}
    parts = {title: _title_parts(plain_title) for title, plain_title in plain_titles.items()}
    wanted = ["microsoft" if word == "ms" else word for word in _app_words(text)]
    plain = _plain_words(text)
    for query in filter(None, (wanted, plain)):
        for title in words:
            if words[title][-len(query) :] == query:
                return title
    program = _program_words(text)
    for title in words:
        if program and parts[title][-1] == program:
            return title
    for title, plain_title in plain_titles.items():
        # Office can add something: "Letter.docx - Word (Unlicensed Product)".
        bare = _title_parts(re.sub(r"\s*\([^()]*\)$", "", plain_title))[-1]
        if program and bare == program:
            return title
    for title in words:
        # "VS Code" and "VSCode" for "main.py - Visual Studio Code"
        for start in range(len(words[title]) - 1):
            *first, last = words[title][start:]
            if "".join(wanted) == "".join(word[0] for word in first) + last:
                return title
    if program_only:
        return None
    for query in filter(None, (wanted, plain)):
        for title in words:
            if _has_words(words[title], query):
                return title

    # A title that the caller saw a moment ago may have changed.
    name_parts = _title_parts(text)
    for title in parts:
        if any(name_parts) and parts[title] == name_parts:
            return title
    rest = name_parts[1:]
    if rest and rest[-1]:
        # Another file in the same project, or another tab in the only window of the browser.
        # "Report 2 - Word" is not enough: that can be a window of its own.
        for same in (
            [title for title in parts if len(rest) > 1 and parts[title][1:] == rest],
            [title for title in parts if title in browser_titles and parts[title][-1] == rest[-1]],
        ):
            if len(same) == 1:
                return same[0]
    return None


_PRIVATE_USE_RE = re.compile(
    r'['
    r'\uE000-\uF8FF'          # BMP Private Use Area
    r'\U000F0000-\U000FFFFD'  # Supplementary Private Use Area-A
    r'\U00100000-\U0010FFFD'  # Supplementary Private Use Area-B
    r']+'
)


def remove_private_use_chars(text: str) -> str:
    """Remove Unicode Private Use Area characters that may cause rendering issues."""
    return _PRIVATE_USE_RE.sub('', text)


# Soft hyphens, zero-width characters, text direction marks and emoji variation selectors.
_INVISIBLE_RE = re.compile(
    r"[\u00ad\u061c\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069\ufe0e\ufe0f\ufeff]"
)
# Any whitespace that is not a single plain space already.
_WHITESPACE_RE = re.compile(r"\s{2,}|[^\S ]")


def normalize_text(text: str | None) -> str:
    """Case-fold text from the screen for comparison with text a caller typed.

    A caller searches for what Snapshot showed or what a person reads. UIA's own
    string can differ from that: an emoji may be a raw surrogate pair, a web page
    puts no-break spaces between words, and icon fonts and invisible characters
    can sit anywhere in a name.
    """
    if not text:
        return ""
    # Repair first: the icons above U+FFFF arrive as surrogate pairs too.
    text = remove_private_use_chars(repair_surrogates(text))
    return _WHITESPACE_RE.sub(" ", _INVISIBLE_RE.sub("", text)).casefold()


def normalize_window_title(text: str | None) -> str:
    """Case-fold a window title for comparison, dropping invisible characters.

    Microsoft Edge puts U+200B between "Microsoft" and "Edge" in its window
    title, so a plain substring test for "Microsoft Edge" never matches.
    """
    return normalize_text(text)


_SURROGATE_RE = re.compile(r'[\ud800-\udfff]')


def repair_surrogates(text: str) -> str:
    """Combine UTF-16 surrogate pairs into real characters, replacing unpaired ones.

    UIA hands back UTF-16 text, and an astral character such as an emoji can
    arrive as its raw surrogate pair (U+1F437 as U+D83D U+DC37) instead of a
    single code point. Python keeps those surrogates in the str quite happily,
    but encoding one to UTF-8 raises UnicodeEncodeError -- so the whole tool
    response fails to serialize and the caller gets nothing back at all, over a
    single emoji in somebody's window title.

    Pair up what can be paired, and replace what cannot with U+FFFD, so a stray
    half-character costs one glyph rather than the entire snapshot.
    """
    if not _SURROGATE_RE.search(text):
        return text

    out: list[str] = []
    i = 0
    end = len(text)
    while i < end:
        code = ord(text[i])
        if 0xD800 <= code <= 0xDBFF and i + 1 < end:
            low = ord(text[i + 1])
            if 0xDC00 <= low <= 0xDFFF:
                out.append(chr(0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)))
                i += 2
                continue
        out.append('\ufffd' if 0xD800 <= code <= 0xDFFF else text[i])
        i += 1
    return ''.join(out)
