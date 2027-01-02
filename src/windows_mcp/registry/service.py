"""
Registry service for the Windows MCP server.
Provides structured operations for reading and writing the Windows Registry
via PowerShell cmdlets.

Key paths are passed with -LiteralPath. Registry key names may contain
wildcard characters (HKCR\\* holds the shell entries for all file types), and
-Path would expand them, reading, writing or deleting every sibling key that
matches instead of the one the caller named. New-Item keeps -Path: it creates
the path as written, and Windows PowerShell 5.1's New-Item has no -LiteralPath.
"""

import logging
import re

from windows_mcp.powershell import PowerShellExecutor
from windows_mcp.powershell.utils import ps_quote
from windows_mcp.registry.views import (
    ALLOWED_REGISTRY_TYPES,
    DEFAULT_LIST_MAX_OUTPUT,
    RegistryType,
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


# Hives the registry provider can reach. Only HKLM: and HKCU: exist as drives by
# default; the others are reachable through the provider path "Registry::".
_HIVES = {
    "HKLM": "HKEY_LOCAL_MACHINE",
    "HKCU": "HKEY_CURRENT_USER",
    "HKCR": "HKEY_CLASSES_ROOT",
    "HKU": "HKEY_USERS",
    "HKCC": "HKEY_CURRENT_CONFIG",
}
_HIVE_PREFIX = re.compile(
    r"(?P<hive>HKLM|HKCU|HKCR|HKU|HKCC|HKEY_LOCAL_MACHINE|HKEY_CURRENT_USER"
    r"|HKEY_CLASSES_ROOT|HKEY_USERS|HKEY_CURRENT_CONFIG):?(?=[\\/]|$)",
    re.IGNORECASE,
)
_REGISTRY_PREFIXES = ("hklm:", "hkcu:", "registry::", "microsoft.powershell.core\\registry::")


def _registry_path(path: str) -> str | None:
    """Return *path* as a registry provider path, or None if it names no registry key.

    "HKCU\\Software" (no drive colon) is a relative file system path to
    PowerShell: Get-Item finds nothing or a file, and New-Item creates
    directories named HKCU\\Software under the working directory. Hive names
    without the colon, the long HKEY_* names and the hives that have no drive
    are rewritten to provider paths; anything else that is not a registry path
    is refused, and so is a path with a "." or ".." segment: PowerShell
    resolves those ("HKCU:\\Software\\.." is HKCU:\\), and no key is named so.
    """
    if _has_dot_segment(path):
        return None
    p = path
    m = _HIVE_PREFIX.match(path)
    if m:
        hive = m["hive"].upper()
        rest = p[m.end() :]
        if hive in ("HKLM", "HKCU"):
            p = f"{hive}:{rest}" if rest else f"{hive}:\\"
        else:
            p = f"Registry::{_HIVES.get(hive, hive)}{rest}"
    if not p.lower().startswith(_REGISTRY_PREFIXES):
        return None
    return p


def _has_dot_segment(path: str) -> bool:
    return any(seg in (".", "..") for seg in re.split(r"[\\/]", path))


def _is_hive_root(ps_path: str) -> bool:
    """True if *ps_path* (from _registry_path) names a whole hive, like "HKCU:\\"."""
    p = ps_path.replace("/", "\\").rstrip("\\")
    low = p.lower()
    if low in ("hklm:", "hkcu:"):
        return True
    for prefix in ("microsoft.powershell.core\\registry::", "registry::"):
        if low.startswith(prefix):
            return "\\" not in p[len(prefix) :].strip("\\")
    return False


def _not_a_registry_path(path: str) -> str:
    if _has_dot_segment(path):
        return (
            f'Error: {path!r} has a "." or ".." segment. '
            "Name the key directly, without relative segments."
        )
    return (
        f"Error: {path!r} is not a registry path. Start it with a hive, "
        'e.g. "HKCU:\\Software\\MyApp" or "HKLM:\\SOFTWARE\\Microsoft".'
    )


# Sets $kind and $value for the value $name of $key, as stored: an ExpandString
# keeps its %VARIABLES%, Binary is .reg hex and DWord/QWord are unsigned.
# RegistryKey.GetValue returns DWord/QWord signed. When $byteLimit is set, a
# longer Binary value shows that many bytes and then its length.
_STORED_VALUE = (
    "$kind = $key.GetValueKind($name); "
    "$value = $key.GetValue($name, $null, 'DoNotExpandEnvironmentNames'); "
    "switch ($kind) { "
    "'DWord' { $value = [BitConverter]::ToUInt32([BitConverter]::GetBytes([int]$value), 0) } "
    "'QWord' { $value = [BitConverter]::ToUInt64([BitConverter]::GetBytes([long]$value), 0) } }; "
    "if ($value -is [byte[]]) { "
    "$length = $value.Count; $bytes = $value; "
    "if ($byteLimit -and $length -gt $byteLimit) { $bytes = $value[0..($byteLimit - 1)] }; "
    "$value = 'hex:' + (($bytes | ForEach-Object { $_.ToString('x2') }) -join ','); "
    'if ($bytes.Count -lt $length) { $value += ",... ($length bytes)" } }; '
)


def get_value(path: str, name: str) -> str:
    """Read a registry value at *path* with the given *name*.

    The answer names the value's type and shows the value as stored, in the form
    set mode takes back: an ExpandString keeps its %VARIABLES% (Get-ItemProperty
    expanded them), a Binary value is .reg hex ("hex:01,02,ff") instead of one
    decimal byte per line, which read the same as a MultiString of numbers, and
    a DWord or QWord is unsigned.
    """
    ps_path = _registry_path(path)
    if ps_path is None:
        return _not_a_registry_path(path)
    q_path = ps_quote(ps_path)
    q_name = ps_quote(name)
    # Value names may contain wildcard characters; file paths such as
    # "setup[1].exe" are common value names. GetValueNames() and GetValue() take
    # the name literally. RegistryKey names the default value "", which the
    # registry provider shows as "(default)".
    command = (
        f"$key = Get-Item -LiteralPath {q_path} -ErrorAction Stop; "
        f"$name = {q_name}; $names = $key.GetValueNames(); "
        f"if ($name -eq '(default)' -and $names -notcontains $name) {{ $name = '' }}; "
        f"if ($names -notcontains $name) {{ throw ('Property ' + {q_name} + "
        f"' does not exist at path ' + {q_path} + '.') }}; "
        + _STORED_VALUE
        + "if ($kind -eq 'MultiString') { $value = $value -join \"`n\" }; "
        'Write-Output "$kind"; Write-Output "$value"'
    )
    response, status = PowerShellExecutor.execute_command(command)
    if status != 0:
        return f'Error reading registry: {response.strip()}'
    # Drop only the line break Write-Output adds; the value may end in its own.
    kind, _, value = response.partition("\n")
    value = value.removesuffix("\n").removesuffix("\r")
    return f'Registry value [{path}] "{name}" (type: {kind.strip()}) = {value}'


def _parse_binary(value: str) -> list[int]:
    """Parse the bytes of a Binary value.

    Bytes are separated by commas or whitespace and written in decimal or with
    a 0x prefix ("1, 2, 0xff"). A leading "hex:" switches to the .reg file
    notation, where every byte is hexadecimal ("hex:01,00,ff").
    """
    text = value.strip()
    base = 10
    if text.lower().startswith("hex:"):
        text, base = text[4:], 16
    result = []
    for token in re.split(r"[\s,]+", text):
        if not token:
            continue
        digits, token_base = token, base
        if token.lower().startswith("0x"):
            digits, token_base = token[2:], 16
        try:
            byte = int(digits, token_base)
        except ValueError:
            raise ValueError(f"{token!r} is not a byte") from None
        if not 0 <= byte <= 255:
            raise ValueError(f"{token!r} is outside 0-255")
        result.append(byte)
    return result


def _value_expression(value: str, reg_type: RegistryType) -> str:
    """Return the PowerShell expression Set-ItemProperty receives as -Value.

    Binary and MultiString values are arrays. Passed as one string, PowerShell
    converts "1,2,3" to the single byte 123 (it reads the commas as thousands
    separators) and stores a multi-line string as one item.
    """
    if reg_type == "Binary":
        return "([byte[]]@(" + ",".join(str(b) for b in _parse_binary(value)) + "))"
    if reg_type == "MultiString":
        items = re.split(r"\r\n|[\r\n]", value)
        if items[-1] == "":
            items.pop()
        return "([string[]]@(" + ",".join(ps_quote(s) for s in items) + "))"
    return ps_quote(value)


# The hive, and the path of a key below it that is separated by backslashes and has a "/".
_KEY_WITH_SLASH = re.compile(
    r"(?P<hive>HKLM:|HKCU:|.*?Registry::[^\\/]+)[\\/]+(?P<key>(?=.*\\)(?=.*/[^\\/]).+)",
    re.IGNORECASE | re.DOTALL,
)


def _create_key_command(ps_path: str) -> str:
    """Return the PowerShell command that creates the key *ps_path*.

    New-Item takes "/" for a separator as well, so "...\\Ciphers\\RC4 128/128" became the key
    "128" in a key "RC4 128". Where backslashes separate the keys, "/" is part of a name,
    unless the part before it is an existing key: with a key "Software", "Software/MyApp\\Sub"
    means a key in it.
    """
    new_item = f"New-Item -Path {ps_quote(ps_path)} -Force | Out-Null"
    m = _KEY_WITH_SLASH.fullmatch(ps_path)
    if m:
        hive = ps_quote(m["hive"] + "\\")
        create = f"(Get-Item -LiteralPath {hive}).CreateSubKey({ps_quote(m['key'])}).Close()"
        parent = ps_quote(f"{m['hive']}\\{m['key'].partition('/')[0]}")
        return f"if (Test-Path -LiteralPath {parent}) {{ {new_item} }} else {{ {create} }}"
    return new_item


def set_value(path: str, name: str, value: str, reg_type: RegistryType = 'String') -> str:
    """Create or update a registry value, creating the key if it does not exist."""
    if reg_type not in ALLOWED_REGISTRY_TYPES:
        return (
            f"Error: invalid registry type '{reg_type}'. "
            f"Allowed: {', '.join(sorted(ALLOWED_REGISTRY_TYPES))}"
        )
    ps_path = _registry_path(path)
    if ps_path is None:
        return _not_a_registry_path(path)
    q_path = ps_quote(ps_path)
    q_name = ps_quote(name)
    try:
        q_value = _value_expression(value, reg_type)
    except ValueError as e:
        return f"Error: invalid {reg_type} value {value!r}: {e}"
    command = (
        f"if (-not (Test-Path -LiteralPath {q_path})) {{ {_create_key_command(ps_path)} }}; "
        f"Set-ItemProperty -LiteralPath {q_path} -Name {q_name} -Value {q_value} -Type {reg_type} -Force"
    )
    response, status = PowerShellExecutor.execute_command(command)
    if status != 0:
        return f'Error writing registry: {response.strip()}'
    return f'Registry value [{path}] "{name}" set to "{value}" (type: {reg_type}).'


def delete_entry(path: str, name: str | None = None) -> str:
    """Delete a registry value when *name* is provided, otherwise remove the entire key."""
    ps_path = _registry_path(path)
    if ps_path is None:
        return _not_a_registry_path(path)
    q_path = ps_quote(ps_path)
    if name is not None:
        if not name:
            # An empty name used to count as no name, so it removed the whole key
            # and every sub-key. The PowerShell cmdlets cannot address a value by
            # an empty name either (get and set fail on it), so refuse it here.
            return "Error: name must not be empty. Omit name to delete the whole key."
        q_name = ps_quote(name)
        # Value names may contain wildcard characters (e.g. "setup[1].exe"),
        # for which Remove-ItemProperty silently succeeds when absent, and it
        # does not resolve "(default)" to the key's unnamed default value "".
        # Use RegistryKey.DeleteValue() directly to match get_value().
        command = (
            f"$key = Get-Item -LiteralPath {q_path} -ErrorAction Stop; "
            "try { "
            f"$name = {q_name}; $names = $key.GetValueNames(); "
            "if ($name -eq '(default)' -and $names -notcontains $name) { $name = '' }; "
            f"if ($names -notcontains $name) {{ throw ('Property ' + {q_name} + "
            f"' does not exist at path ' + {q_path} + '.') }}; "
            "$writable = $key.OpenSubKey('', $true); "
            f"if ($null -eq $writable) {{ throw ('Cannot open registry key ' + {q_path} + ' for writing.') }}; "
            "try { $writable.DeleteValue($name, $true) } finally { $writable.Close() } "
            "} finally { $key.Close() }"
        )
        response, status = PowerShellExecutor.execute_command(command)
        if status != 0:
            return f'Error deleting registry value: {response.strip()}'
        return f'Registry value [{path}] "{name}" deleted.'
    if _is_hive_root(ps_path):
        # Remove-Item -Recurse on a hive root would try to wipe every key in it.
        return f"Error: {path!r} is a whole hive. Name the key under it to delete."
    command = f"Remove-Item -LiteralPath {q_path} -Recurse -Force"
    response, status = PowerShellExecutor.execute_command(command)
    if status != 0:
        return f'Error deleting registry key: {response.strip()}'
    return f'Registry key [{path}] deleted.'


# Items of a multi-string value, and bytes of a binary value, that list mode
# shows before an ellipsis. Format-List shows 4 items by default; get mode
# returns the whole value.
_LIST_ITEM_LIMIT = 256


def cap_list_output(text: str, max_output: int) -> str:
    """Keep the head and tail of *text* when it exceeds *max_output* characters.

    A large key can produce more text than an MCP client accepts, and the client
    then drops the whole result. Keeping both ends preserves the first values
    and the sub-keys; max_output=0 disables capping, as in the PowerShell tool.
    """
    if max_output <= 0 or len(text) <= max_output:
        return text
    if max_output < 5:
        return text[:max_output]

    def make_marker(omitted: int) -> str:
        return (
            f"\n...[Output truncated: {omitted:,} of {len(text):,} characters omitted. "
            "Raise max_output (0 disables capping) to see more of this key.]...\n"
        )

    marker = make_marker(len(text))
    if len(marker) + 2 > max_output:
        marker = "..."
    budget = max_output - len(marker)
    head = max(budget * 2 // 5, 1)
    tail = budget - head
    if marker != "...":
        marker = make_marker(len(text) - head - tail)
    return text[:head] + marker + text[-tail:]


def list_key(path: str, max_output: int = DEFAULT_LIST_MAX_OUTPUT) -> str:
    """List values and sub-keys under *path*.

    Each value is listed as "name (type) : value", with the value as stored:
    an ExpandString keeps its %VARIABLES%, Binary is .reg hex and DWord/QWord
    are unsigned, as in get mode. A multi-string value is listed as
    "{a, b}"; get mode gives it one item per line, the form set takes.
    Get-ItemProperty expanded the %VARIABLES% of an ExpandString and did not
    say which type a value had. A binary value longer than _LIST_ITEM_LIMIT
    bytes is cut there, followed by its length.

    The answer is capped at *max_output* characters (20,000 by default; 0
    disables the cap). When it is cut, the head and tail are kept and a note
    says how many characters were omitted and how to raise the limit.
    """
    ps_path = _registry_path(path)
    if ps_path is None:
        return _not_a_registry_path(path)
    q_path = ps_quote(ps_path)
    # Read every value name from the key itself (Get-ItemProperty also added
    # PS* provider properties), show up to _LIST_ITEM_LIMIT items of a
    # multi-string value instead of 4, and keep Windows PowerShell 5.1 from
    # wrapping long values at the console width.
    command = (
        f"$FormatEnumerationLimit = {_LIST_ITEM_LIMIT}; $byteLimit = {_LIST_ITEM_LIMIT}; "
        f"$key = Get-Item -LiteralPath {q_path} -ErrorAction Stop; "
        "$listed = [ordered]@{}; "
        "foreach ($name in $key.GetValueNames()) { "
        + _STORED_VALUE
        + "$label = if ($name) { $name } else { '(default)' }; "
        '$listed["$label ($kind)"] = $value }; '
        "$values = if ($listed.Count) { ([pscustomobject]$listed "
        "| Format-List | Out-String -Width ([int]::MaxValue)).Trim() } else { '' }; "
        # Get-ChildItem would leave out sub-keys the user can't open and misread names with "/".
        '$subkeys = $key.GetSubKeyNames() -join "`n"; '
        'if ($values) { Write-Output "Values:`n$values" }; '
        'if ($subkeys) { Write-Output "`nSub-Keys:`n$subkeys" }; '
        "if (-not $values -and -not $subkeys) { Write-Output 'No values or sub-keys found.' }"
    )
    response, status = PowerShellExecutor.execute_command(command)
    if status != 0:
        return f'Error listing registry: {response.strip()}'
    answer = f'Registry key [{path}]:\n{response.strip()}'
    return cap_list_output(answer, max_output)
