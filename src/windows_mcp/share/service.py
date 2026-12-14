"""Format shares and drive mappings, and translate WebDAV URLs.

The redirector wants a UNC path, so an ``http(s)://`` URL is converted to the
DavWWWRoot form here instead of making every caller learn it.
"""

from __future__ import annotations

import os
import re
from urllib.parse import unquote, urlparse

from windows_mcp.share import api

MODES = {"list", "info", "add", "modify", "delete", "mappings", "mount", "unmount"}
ALIASES = {
    "shares": "list",
    "drives": "mappings",
    "connections": "mappings",
    "map": "mount",
    "unmap": "unmount",
    "disconnect": "unmount",
}
_DRIVE = re.compile(r"^[A-Za-z](:)?$")

#: Win32/NERR codes whose default text sends people in the wrong direction.
MOUNT_HINTS = {
    53: "the network path was not found",
    67: "the WebDAV redirector is unavailable; check that the WebClient service is enabled",
    85: "that drive letter is already in use",
    1203: "the network provider could not reach the path",
    1219: "conflicting credentials; disconnect the existing connection first",
    1326: "logon failure; check the user name and password",
}


def _hint(error: api.ShareError, hints: dict[int, str]) -> api.ShareError:
    hint = hints.get(error.code or -1)
    if not hint:
        return error
    return api.ShareError(f"{error} ({hint})", error.code)


def to_unc(remote: str) -> str:
    """Convert an http(s) WebDAV URL to the UNC form the redirector needs."""
    text = remote.strip()
    if not text.lower().startswith(("http://", "https://")):
        return text
    parsed = urlparse(text)
    host = parsed.hostname or ""
    if not host:
        raise ValueError("remote URL has no host")
    if parsed.scheme.lower() == "https":
        server = f"\\\\{host}@SSL"
        if parsed.port and parsed.port != 443:
            server += f"@{parsed.port}"
    else:
        server = f"\\\\{host}@{parsed.port or 80}"
    path = unquote(parsed.path).strip("/").replace("/", "\\")
    return f"{server}\\DavWWWRoot" + (f"\\{path}" if path else "")


def normalize_drive(drive: str) -> str:
    text = drive.strip().upper()
    if not text:
        return ""
    if not _DRIVE.match(text):
        raise ValueError("drive must be a single letter, optionally followed by ':'")
    return text if text.endswith(":") else f"{text}:"


def _uses(current: int, maximum: int) -> str:
    # 0 and 0xFFFFFFFF both mean "no limit" coming back from NetShareEnum.
    limit = "-" if maximum in (0, 0xFFFFFFFF) else str(maximum)
    return f"{current}/{limit}"


def run_list() -> str:
    shares = api.list_shares()
    if not shares:
        return "No shares are defined."
    header = f"{len(shares)} share{'s' if len(shares) != 1 else ''}"
    rows = [
        " | ".join(
            [
                share.name,
                share.path or "-",
                share.kind,
                share.remark or "-",
                _uses(share.current_uses, share.max_uses),
            ]
        )
        for share in shares
    ]
    return "\n".join([header, *rows])


def _require_share(name: str) -> api.ShareInfo:
    wanted = name.strip().casefold()
    if not wanted:
        raise ValueError('name is required for this mode; mode="list" shows the shares')
    for share in api.list_shares():
        if share.name.casefold() == wanted:
            return share
    known = ", ".join(share.name for share in api.list_shares()[:10]) or "none"
    raise ValueError(f"There is no share named '{name}'. Shares: {known}")


def run_info(name: str) -> str:
    share = _require_share(name)
    return "\n".join(
        [
            share.name,
            f"path: {share.path or '-'}",
            f"kind: {share.kind}",
            f"remark: {share.remark or '-'}",
            f"uses: {_uses(share.current_uses, share.max_uses)}",
        ]
    )


def run_add(
    name: str,
    path: str,
    remark: str | None = None,
    max_users: int = 0,
) -> str:
    share_name = name.strip()
    target = path.strip()
    if not share_name:
        raise ValueError('name is required for mode="add"')
    if not target:
        raise ValueError('path is required for mode="add"')
    if not os.path.isdir(target):
        raise ValueError(f"'{target}' is not an existing directory")
    if max_users < 0:
        raise ValueError("max_users must be 0 (unlimited) or a positive number")
    try:
        api.add_share(share_name, target, remark or "", max_users)
    except api.ShareError as exc:
        if exc.code == 5:
            raise api.ShareError(
                f"{exc} Creating a share needs the admin endpoint.", 5
            ) from exc
        raise
    return f"Created share '{share_name}' for '{target}'."


def run_modify(name: str, remark: str | None = None, max_users: int | None = None) -> str:
    share = _require_share(name)
    if remark is None and max_users is None:
        raise ValueError('mode="modify" needs remark or max_users')
    if max_users is not None and max_users < 0:
        raise ValueError("max_users must be 0 (unlimited) or a positive number")
    try:
        api.modify_share(share.name, remark=remark, max_uses=max_users)
    except api.ShareError as exc:
        if exc.code == 5:
            raise api.ShareError(
                f"{exc} Changing a share needs the admin endpoint.", 5
            ) from exc
        raise
    changed = []
    if remark is not None:
        changed.append(f"remark='{remark}'")
    if max_users is not None:
        changed.append(f"max_users={max_users}")
    return f"Modified share '{share.name}': " + ", ".join(changed) + "."


def run_delete(name: str) -> str:
    share = _require_share(name)
    try:
        api.delete_share(share.name)
    except api.ShareError as exc:
        if exc.code == 5:
            raise api.ShareError(
                f"{exc} Deleting a share needs the admin endpoint.", 5
            ) from exc
        raise
    return f"Deleted share '{share.name}'."


def run_mappings() -> str:
    mappings = api.list_mappings()
    if not mappings:
        return "No network drives are connected."
    header = f"{len(mappings)} mapping{'s' if len(mappings) != 1 else ''}"
    rows = [
        " | ".join(
            [
                mapping.local or "-",
                mapping.remote,
                mapping.provider or "-",
                "connected" if mapping.connected else "remembered",
            ]
        )
        for mapping in mappings
    ]
    return "\n".join([header, *rows])


def run_mount(
    remote: str,
    drive: str = "",
    user: str = "",
    password: str = "",
    persistent: bool = False,
) -> str:
    target = remote.strip()
    if not target:
        raise ValueError('remote is required for mode="mount"')
    parsed = urlparse(target)
    if parsed.username and not user:
        user = unquote(parsed.username)
    if parsed.password and not password:
        password = unquote(parsed.password)
    path = to_unc(target)
    letter = normalize_drive(drive)
    label = letter or path
    try:
        api.mount(path, drive=letter, user=user, password=password, persistent=persistent)
    except api.ShareError as exc:
        raise _hint(exc, MOUNT_HINTS) from exc
    verb = "Mounted" if letter else "Connected to"
    suffix = " (persistent)" if persistent else ""
    return f"{verb} '{label}' -> '{path}'{suffix}."


def run_unmount(drive: str) -> str:
    name = drive.strip()
    if not name:
        raise ValueError('drive is required for mode="unmount"')
    name = normalize_drive(name)
    try:
        api.unmount(name)
    except api.ShareError as exc:
        raise _hint(exc, MOUNT_HINTS) from exc
    return f"Disconnected '{name}'."


def run(
    mode: str = "list",
    name: str = "",
    path: str = "",
    remark: str | None = None,
    max_users: int = 0,
    drive: str = "",
    remote: str = "",
    user: str = "",
    password: str = "",
    persistent: bool = False,
) -> str:
    """Dispatch a tool call. Raises ValueError or api.ShareError."""
    normalized = (mode or "list").strip().lower().replace("-", "_")
    normalized = ALIASES.get(normalized, normalized)
    if normalized not in MODES:
        raise ValueError(
            "mode must be one of: list, info, add, modify, delete, mappings, mount, unmount"
        )
    if normalized == "list":
        return run_list()
    if normalized == "mappings":
        return run_mappings()
    if normalized == "info":
        return run_info(name)
    if normalized == "add":
        return run_add(name, path, remark=remark, max_users=max_users)
    if normalized == "modify":
        return run_modify(name, remark=remark, max_users=max_users if max_users else None)
    if normalized == "delete":
        return run_delete(name)
    if normalized == "mount":
        return run_mount(remote, drive, user, password, persistent)
    return run_unmount(drive)
