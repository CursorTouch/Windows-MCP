"""Registry list caps its answer by characters (max_output), not by entry count.

A normal key, even one with a couple hundred entries, stays complete; a huge
key is cut to max_output characters and says how much was omitted and how to
raise the limit (0 disables capping).
"""

import sys
import uuid
import winreg
from collections.abc import Iterator

import pytest

from windows_mcp import registry
from windows_mcp.registry.views import DEFAULT_LIST_MAX_OUTPUT

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="writes the Windows registry")

SUBKEY_PREFIX = r"Software\windows-mcp-test-list-"


@pytest.fixture
def key() -> Iterator[str]:
    subkey = SUBKEY_PREFIX + uuid.uuid4().hex
    yield subkey
    registry.delete_entry(path=f"HKCU:\\{subkey}")


def _make(subkey: str, *, values: int = 0, subkeys: int = 0) -> None:
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, subkey) as handle:
        for index in range(values):
            winreg.SetValueEx(handle, f"v{index:04d}", 0, winreg.REG_SZ, f"value {index}")
    for index in range(subkeys):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{subkey}\\s{index:04d}"):
            pass


def _listed(subkey: str, **kwargs) -> str:
    return registry.list_key(path=f"HKCU:\\{subkey}", **kwargs)


def _count(lines: list[str], needle: str) -> int:
    return sum(1 for line in lines if needle in line)


def test_default_max_output_is_documented():
    assert DEFAULT_LIST_MAX_OUTPUT == 20_000


def test_a_normal_key_is_listed_in_full(key):
    _make(key, values=120, subkeys=120)

    lines = _listed(key).splitlines()

    assert not any("Output truncated" in line for line in lines)
    assert _count(lines, " (String) : ") == 120
    subkeys = [
        line for line in lines[lines.index("Sub-Keys:") + 1 :] if not line.startswith("...")
    ]
    assert len(subkeys) == 120


def test_a_large_key_is_cut_by_characters_and_names_max_output(key):
    _make(key, values=250, subkeys=250)
    full = _listed(key, max_output=0)

    capped = _listed(key, max_output=2000)

    assert len(full) > 2000
    assert len(capped) <= 2000
    assert "...[Output truncated:" in capped
    assert "max_output" in capped
    assert "0 disables" in capped
    # Both ends are kept: the first value and the last sub-key.
    assert "v0000 (String)" in capped
    assert "s0249" in capped


def test_max_output_zero_disables_the_cap(key):
    _make(key, values=80, subkeys=80)

    full = _listed(key, max_output=0)
    capped = _listed(key, max_output=200)

    assert "Output truncated" not in full
    assert "...[Output truncated:" in capped
    assert len(full) > len(capped)
