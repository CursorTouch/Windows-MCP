"""Registry list caps how many values and sub-keys one answer shows.

Both come from the same budget so a key with thousands of entries cannot flood
the context; the note says what was hidden, and get mode still reads one value.
"""

import sys
import uuid
import winreg
from collections.abc import Iterator

import pytest

from windows_mcp import registry
from windows_mcp.registry.views import MAX_LIST_ITEMS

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


def _listed(subkey: str) -> str:
    return registry.list_key(path=f"HKCU:\\{subkey}")


def _count(lines: list[str], needle: str) -> int:
    return sum(1 for line in lines if needle in line)


def test_max_list_items_is_the_documented_budget():
    assert MAX_LIST_ITEMS == 200


def test_many_values_are_capped_and_reported(key):
    _make(key, values=250)

    lines = _listed(key).splitlines()

    assert "... (showing 200 of 250 values)" in lines
    # One row per value: "v0123 (String) : value 123".
    assert _count(lines, " (String) : ") == 200


def test_many_subkeys_are_capped_and_reported(key):
    _make(key, subkeys=250)

    lines = _listed(key).splitlines()

    assert "... (showing 200 of 250 sub-keys)" in lines
    subkeys = [
        line for line in lines[lines.index("Sub-Keys:") + 1 :] if not line.startswith("...")
    ]
    assert len(subkeys) == 200


def test_values_and_subkeys_share_one_budget(key):
    _make(key, values=150, subkeys=150)

    lines = _listed(key).splitlines()

    # Values come first, so they all fit and only the sub-keys are cut.
    assert not any("showing" in line and "values" in line for line in lines)
    assert "... (showing 50 of 150 sub-keys)" in lines
    subkeys = [
        line for line in lines[lines.index("Sub-Keys:") + 1 :] if not line.startswith("...")
    ]
    assert len(subkeys) == 50


def test_values_can_use_the_whole_budget(key):
    _make(key, values=200, subkeys=5)

    lines = _listed(key).splitlines()

    assert "... (showing 0 of 5 sub-keys)" in lines
    assert _count(lines, " (String) : ") == 200


def test_a_small_key_is_listed_in_full(key):
    _make(key, values=2, subkeys=2)

    lines = _listed(key).splitlines()

    assert not any("showing" in line for line in lines)
    assert _count(lines, " (String) : ") == 2
    subkeys = [
        line for line in lines[lines.index("Sub-Keys:") + 1 :] if not line.startswith("...")
    ]
    assert len(subkeys) == 2
