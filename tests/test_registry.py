import shutil
import sys
import uuid
import winreg
from unittest.mock import patch

import pytest

from windows_mcp import registry
from windows_mcp.powershell import PowerShellExecutor
from windows_mcp.powershell.utils import ps_quote


EXECUTE_COMMAND_PATH = "windows_mcp.powershell.PowerShellExecutor.execute_command"


class TestPsQuote:
    def test_simple_string(self):
        assert ps_quote("hello") == "'hello'"

    def test_single_quote_escaping(self):
        assert ps_quote("it's") == "'it''s'"

    @pytest.mark.parametrize("quote", ["\u2018", "\u2019", "\u201a", "\u201b"])
    def test_typographic_single_quote_escaping(self, quote):
        # PowerShell treats these like the ASCII apostrophe inside a single-quoted string.
        assert ps_quote(f"it{quote}s") == f"'it{quote}{quote}s'"

    def test_double_quotes_not_escaped(self):
        assert ps_quote('say "hi"') == """'say "hi"'"""

    def test_dollar_sign_not_expanded(self):
        assert ps_quote("$env:PATH") == "'$env:PATH'"

    def test_empty_string(self):
        assert ps_quote("") == "''"

    def test_registry_path(self):
        result = ps_quote("HKCU:\\Software\\Test")
        assert result == "'HKCU:\\Software\\Test'"


class TestRegistryGet:
    def test_success(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("DWord\r\n42\r\n", 0)):
            result = registry.get_value(path="HKCU:\\Software\\Test", name="MyValue")
        assert result == 'Registry value [HKCU:\\Software\\Test] "MyValue" (type: DWord) = 42'

    def test_failure(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("Property not found", 1)):
            result = registry.get_value(path="HKCU:\\Software\\Test", name="Missing")
        assert 'Error reading registry' in result
        assert 'Property not found' in result

    def test_command_uses_ps_quote(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("val", 0)) as mock_exec:
            registry.get_value(path="HKCU:\\Software\\O'Reilly", name="key's")
        cmd = mock_exec.call_args[0][0]
        assert "HKCU:\\Software\\O''Reilly" in cmd
        assert "key''s" in cmd


class TestRegistrySet:
    def test_success(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)):
            result = registry.set_value(path="HKCU:\\Software\\Test", name="MyKey", value="hello")
        assert 'set to' in result
        assert '"hello"' in result

    def test_failure(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("Access denied", 1)):
            result = registry.set_value(path="HKLM:\\Software\\Test", name="Key", value="val")
        assert 'Error writing registry' in result

    def test_invalid_type(self):
        with patch(EXECUTE_COMMAND_PATH) as mock_exec:
            result = registry.set_value(path="HKCU:\\Test", name="Key", value="val", reg_type="Invalid")
        assert 'Error: invalid registry type' in result
        assert 'Invalid' in result
        mock_exec.assert_not_called()

    def test_all_valid_types(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)):
            for reg_type in ("String", "ExpandString", "Binary", "DWord", "MultiString", "QWord"):
                result = registry.set_value(path="HKCU:\\Test", name="K", value="1", reg_type=reg_type)
                assert 'Error' not in result

    @pytest.mark.parametrize(
        ("value", "expression"),
        [
            ("1,2,3", "([byte[]]@(1,2,3))"),
            ("0xde, 0xad", "([byte[]]@(222,173))"),
            ("hex:9e,1e,07,80", "([byte[]]@(158,30,7,128))"),
            ("222", "([byte[]]@(222))"),
            ("", "([byte[]]@())"),
        ],
    )
    def test_binary_value_is_byte_array(self, value, expression):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            registry.set_value(path="HKCU:\\Test", name="K", value=value, reg_type="Binary")
        assert f"-Value {expression} -Type Binary" in mock_exec.call_args[0][0]

    @pytest.mark.parametrize("value", ["deadbeef", "1,256", "0xzz"])
    def test_invalid_binary_value(self, value):
        with patch(EXECUTE_COMMAND_PATH) as mock_exec:
            result = registry.set_value(path="HKCU:\\Test", name="K", value=value, reg_type="Binary")
        assert result.startswith("Error: invalid Binary value")
        mock_exec.assert_not_called()

    def test_multistring_value_is_one_item_per_line(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            registry.set_value(
                path="HKCU:\\Test", name="K", value="a\r\nit's\nc", reg_type="MultiString"
            )
        cmd = mock_exec.call_args[0][0]
        assert "-Value ([string[]]@('a','it''s','c')) -Type MultiString" in cmd

    @pytest.mark.parametrize("separator", ["\x0c", "\x1d", "\x85", "\u2028", "\u2029"])
    def test_multistring_splits_only_at_line_breaks(self, separator):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            registry.set_value(
                path="HKCU:\\Test", name="K", value=f"a{separator}b\nc\n", reg_type="MultiString"
            )
        cmd = mock_exec.call_args[0][0]
        assert f"-Value ([string[]]@('a{separator}b','c')) -Type MultiString" in cmd

    @pytest.mark.parametrize(
        ("value", "items"), [("", ""), ("a\n\n", "'a',''"), ("a\rb", "'a','b'")]
    )
    def test_multistring_keeps_empty_items_and_bare_carriage_returns(self, value, items):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            registry.set_value(path="HKCU:\\Test", name="K", value=value, reg_type="MultiString")
        cmd = mock_exec.call_args[0][0]
        assert f"-Value ([string[]]@({items})) -Type MultiString" in cmd

    def test_creates_key_if_missing(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            registry.set_value(path="HKCU:\\Software\\NewKey", name="Val", value="1")
        cmd = mock_exec.call_args[0][0]
        assert "New-Item" in cmd
        assert "Test-Path" in cmd


class TestRegistryDelete:
    def test_delete_value(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            result = registry.delete_entry(path="HKCU:\\Software\\Test", name="MyValue")
        assert 'deleted' in result
        assert '"MyValue"' in result
        cmd = mock_exec.call_args[0][0]
        assert "Remove-ItemProperty" not in cmd
        assert "$writable.DeleteValue($name, $true)" in cmd

    def test_delete_key(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            result = registry.delete_entry(path="HKCU:\\Software\\Test", name=None)
        assert 'key' in result.lower()
        assert 'deleted' in result
        cmd = mock_exec.call_args[0][0]
        assert "Remove-Item" in cmd
        assert "-Recurse" in cmd

    def test_delete_value_failure(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("Not found", 1)):
            result = registry.delete_entry(path="HKCU:\\Software\\Test", name="Missing")
        assert 'Error deleting registry value' in result

    def test_delete_key_failure(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("Access denied", 1)):
            result = registry.delete_entry(path="HKCU:\\Software\\Protected")
        assert 'Error deleting registry key' in result

    def test_empty_value_name_deletes_nothing(self):
        # An empty name is a value name, not a missing one: it must not fall
        # through to removing the whole key.
        with patch(EXECUTE_COMMAND_PATH) as mock_exec:
            result = registry.delete_entry(path="HKCU:\\Software\\Test", name="")
        assert result == "Error: name must not be empty. Omit name to delete the whole key."
        mock_exec.assert_not_called()


class TestRegistryList:
    def test_success(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("Values:\nMyKey : hello\n\nSub-Keys:\nChild1", 0)):
            result = registry.list_key(path="HKCU:\\Software\\Test")
        assert 'MyKey' in result
        assert 'hello' in result
        assert 'Child1' in result

    def test_failure(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("Path not found", 1)):
            result = registry.list_key(path="HKCU:\\Software\\Missing")
        assert 'Error listing registry' in result

    def test_empty(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("No values or sub-keys found.", 0)):
            result = registry.list_key(path="HKCU:\\Software\\Empty")
        assert 'No values or sub-keys found' in result

    def _command(self):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            registry.list_key(path="HKCU:\\Software\\Test")
        return mock_exec.call_args[0][0]

    def test_lists_value_names_from_the_key(self):
        # Get-ItemProperty added five PS* provider properties, and a PS* filter
        # also hid registry values such as PSModulePath. The key's own value
        # names need no filter.
        cmd = self._command()
        assert "PS*" not in cmd
        assert "Get-ItemProperty" not in cmd
        assert "$key.GetValueNames()" in cmd

    def test_raises_item_limit_and_line_width(self):
        # Format-List shows 4 items of an array value by default, and Windows
        # PowerShell 5.1 wraps long values at the console width (120 columns).
        cmd = self._command()
        assert "$FormatEnumerationLimit = 256;" in cmd.split("Format-List")[0]
        assert "Out-String -Width ([int]::MaxValue)" in cmd


class TestRegistryLiteralPath:
    """Key names may contain wildcards (HKCR\\* is a real key); -Path would expand
    them and act on every sibling key that matches."""

    PATH = "HKCU:\\Software\\Classes\\*\\shell\\Demo"

    def _command(self, func, **kwargs):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            func(path=self.PATH, **kwargs)
        return mock_exec.call_args[0][0]

    def _assert_literal(self, cmd):
        assert f"-LiteralPath {ps_quote(self.PATH)}" in cmd
        # New-Item has no -LiteralPath and creates the path as written.
        assert cmd.count(" -Path ") == cmd.count("New-Item -Path ")

    def test_get(self):
        self._assert_literal(self._command(registry.get_value, name="MyValue"))

    def test_set(self):
        cmd = self._command(registry.set_value, name="MyValue", value="1")
        self._assert_literal(cmd)
        assert f"Test-Path -LiteralPath {ps_quote(self.PATH)}" in cmd
        assert f"Set-ItemProperty -LiteralPath {ps_quote(self.PATH)}" in cmd

    def test_delete_value(self):
        self._assert_literal(self._command(registry.delete_entry, name="MyValue"))

    def test_delete_key(self):
        self._assert_literal(self._command(registry.delete_entry, name=None))

    def test_list(self):
        cmd = self._command(registry.list_key)
        self._assert_literal(cmd)
        assert f"Get-Item -LiteralPath {ps_quote(self.PATH)}" in cmd


@pytest.mark.skipif(sys.platform != "win32", reason="writes the Windows registry")
class TestRegistryArrayValuesRoundTrip:
    """Binary and MultiString values reach the registry as arrays, not one string."""

    @pytest.fixture
    def key(self):
        path = f"HKCU:\\Software\\windows-mcp-test-{uuid.uuid4().hex}"
        yield path
        registry.delete_entry(path=path)

    def _stored(self, key):
        output, status = PowerShellExecutor.execute_command(
            f"(Get-Item -LiteralPath {ps_quote(key)}).GetValue('V') -join '|'", timeout=60
        )
        assert status == 0, output
        return output.strip()

    def test_binary(self, key):
        result = registry.set_value(path=key, name="V", value="1,2,3", reg_type="Binary")
        assert "set to" in result, result
        assert self._stored(key) == "1|2|3"

    def test_multistring(self, key):
        result = registry.set_value(path=key, name="V", value="a\nb", reg_type="MultiString")
        assert "set to" in result, result
        assert self._stored(key) == "a|b"


@pytest.mark.skipif(sys.platform != "win32", reason="writes the Windows registry")
class TestRegistrySetKeyNameWithSlash:
    """Key names may contain "/", as "RC4 128/128" of the Windows TLS settings does."""

    @pytest.fixture
    def key(self):
        name = f"windows-mcp-test-{uuid.uuid4().hex}"
        yield name
        registry.delete_entry(path=f"HKCU:\\Software\\{name}")

    def _subkeys(self, path):
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as opened:
            return [winreg.EnumKey(opened, i) for i in range(winreg.QueryInfoKey(opened)[0])]

    @pytest.mark.parametrize("shell", ["pwsh", "powershell"])
    @pytest.mark.parametrize("hive", ["HKCU:", "HKCU", "HKEY_CURRENT_USER", "Registry::HKCU"])
    def test_creates_the_named_key(self, key, hive, shell, monkeypatch):
        executable = shutil.which(shell)
        if executable is None:
            pytest.skip(f"{shell} is not installed")
        monkeypatch.setattr(
            "windows_mcp.powershell.service._resolve_shell", lambda *_args: executable
        )
        path = f"{hive}\\Software\\{key}\\RC4 128/128"

        result = registry.set_value(path=path, name="Enabled", value="0", reg_type="DWord")

        assert "set to" in result, result
        assert self._subkeys(f"Software\\{key}") == ["RC4 128/128"]
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, f"Software\\{key}\\RC4 128/128"
        ) as opened:
            assert winreg.QueryValueEx(opened, "Enabled") == (0, winreg.REG_DWORD)

    def test_slash_after_an_existing_key_separates_keys(self, key):
        registry.set_value(path=f"HKCU:\\Software\\{key}\\App", name="V", value="1")

        path = f"HKCU:\\Software\\{key}\\App/Child\\Sub"
        result = registry.set_value(path=path, name="V", value="1")

        assert "set to" in result, result
        assert self._subkeys(f"Software\\{key}") == ["App"]
        assert self._subkeys(f"Software\\{key}\\App") == ["Child"]
        assert self._subkeys(f"Software\\{key}\\App\\Child") == ["Sub"]

    def test_slashes_alone_still_separate_keys(self, key):
        result = registry.set_value(path=f"HKCU:/Software/{key}/Child", name="V", value="1")
        assert "set to" in result, result
        assert self._subkeys(f"Software\\{key}") == ["Child"]


@pytest.mark.skipif(sys.platform != "win32", reason="writes the Windows registry")
class TestRegistryGetWildcardValueName:
    """Value names may contain [ ] * ?, as file paths such as "setup[1].exe" do.
    Get mode must return the value with exactly that name."""

    VALUES = {"setup1.exe": "other app", "setup[1].exe": "target", "*": "star"}

    @pytest.fixture
    def key(self):
        path = f"HKCU:\\Software\\windows-mcp-test-{uuid.uuid4().hex}"
        for name, value in self.VALUES.items():
            result = registry.set_value(path=path, name=name, value=value)
            assert "set to" in result, result
        yield path
        registry.delete_entry(path=path)

    @pytest.mark.parametrize("name", list(VALUES))
    def test_reads_the_named_value(self, key, name):
        result = registry.get_value(path=key, name=name)
        assert result == f'Registry value [{key}] "{name}" (type: String) = {self.VALUES[name]}'

    def test_missing_name_is_an_error(self, key):
        # Get-ItemProperty returns no property, and no error, for a missing name
        # that contains a wildcard character.
        result = registry.get_value(path=key, name="setup?.exe")
        assert result.startswith("Error reading registry:"), result
        assert "setup?.exe" in result, result


@pytest.mark.skipif(sys.platform != "win32", reason="writes the Windows registry")
def test_delete_with_empty_value_name_keeps_the_key():
    key = f"HKCU:\\Software\\windows-mcp-test-{uuid.uuid4().hex}"
    assert "set to" in registry.set_value(path=key, name="V", value="kept")
    assert "set to" in registry.set_value(path=f"{key}\\Child", name="V", value="kept")
    try:
        result = registry.delete_entry(path=key, name="")
        assert result.startswith("Error:"), result
        assert registry.get_value(path=key, name="V").endswith('"V" (type: String) = kept')
        assert registry.get_value(path=f"{key}\\Child", name="V").endswith(
            '"V" (type: String) = kept'
        )
    finally:
        registry.delete_entry(path=key)


@pytest.mark.skipif(sys.platform != "win32", reason="writes the Windows registry")
class TestRegistryDeleteDefaultAndWildcardValueName:
    """Delete mode must delete the key's (default) value, delete wildcard value
    names literally, and report an error when a wildcard name is absent."""

    @pytest.fixture
    def key(self):
        path = f"HKCU:\\Software\\windows-mcp-test-{uuid.uuid4().hex}"
        yield path
        registry.delete_entry(path=path)

    def test_deletes_default_value_and_errors_when_absent(self, key):
        assert "set to" in registry.set_value(path=key, name="(default)", value="dflt")
        assert "set to" in registry.set_value(path=key, name="Other", value="keep")

        result = registry.delete_entry(path=key, name="(default)")
        assert result == f'Registry value [{key}] "(default)" deleted.'
        assert registry.get_value(path=key, name="(default)").startswith("Error reading registry:")
        assert registry.get_value(path=key, name="Other").endswith('"Other" (type: String) = keep')

        missing = registry.delete_entry(path=key, name="(default)")
        assert missing.startswith("Error deleting registry value:"), missing
        assert "(default)" in missing

    def test_literal_default_value_deleted_before_unnamed_default(self, key):
        import winreg

        subkey = key.removeprefix("HKCU:\\")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, subkey) as handle:
            winreg.SetValueEx(handle, "", 0, winreg.REG_SZ, "unnamed")
            winreg.SetValueEx(handle, "(default)", 0, winreg.REG_SZ, "literal")

        first = registry.delete_entry(path=key, name="(default)")
        assert first == f'Registry value [{key}] "(default)" deleted.'
        assert registry.get_value(path=key, name="(default)").endswith(
            '"(default)" (type: String) = unnamed'
        )

        second = registry.delete_entry(path=key, name="(default)")
        assert second == f'Registry value [{key}] "(default)" deleted.'
        assert registry.get_value(path=key, name="(default)").startswith("Error reading registry:")

    def test_deletes_wildcard_value_names_literally_and_errors_when_missing(self, key):
        for name, value in (
            ("setup1.exe", "other app"),
            ("setup[1].exe", "target"),
            ("*", "star"),
        ):
            assert "set to" in registry.set_value(path=key, name=name, value=value)

        missing = registry.delete_entry(path=key, name="setup?.exe")
        assert missing.startswith("Error deleting registry value:"), missing
        assert "setup?.exe" in missing

        assert (
            registry.delete_entry(path=key, name="setup[1].exe")
            == f'Registry value [{key}] "setup[1].exe" deleted.'
        )
        assert registry.get_value(path=key, name="setup1.exe").endswith(
            '"setup1.exe" (type: String) = other app'
        )
        assert registry.delete_entry(path=key, name="setup[1].exe").startswith(
            "Error deleting registry value:"
        )

        assert (
            registry.delete_entry(path=key, name="*") == f'Registry value [{key}] "*" deleted.'
        )
        assert registry.get_value(path=key, name="setup1.exe").endswith(
            '"setup1.exe" (type: String) = other app'
        )
        assert registry.delete_entry(path=key, name="*").startswith(
            "Error deleting registry value:"
        )


class TestRegistryHivePaths:
    """A hive without the drive colon ("HKCU\\Software") is a relative file system
    path to PowerShell: get and list read a file or nothing, and set creates
    directories named after the key under the working directory."""

    @pytest.mark.parametrize(
        "path, expected",
        [
            ("HKCU\\Software\\WindowsMCPTest", "HKCU:\\Software\\WindowsMCPTest"),
            ("hklm\\SOFTWARE\\Microsoft", "HKLM:\\SOFTWARE\\Microsoft"),
            ("HKCU", "HKCU:\\"),
            ("HKEY_CURRENT_USER\\Software\\Test", "Registry::HKEY_CURRENT_USER\\Software\\Test"),
            ("HKCR\\*\\shell", "Registry::HKEY_CLASSES_ROOT\\*\\shell"),
            ("HKU:\\.DEFAULT\\Control Panel", "Registry::HKEY_USERS\\.DEFAULT\\Control Panel"),
            ("HKCC\\System", "Registry::HKEY_CURRENT_CONFIG\\System"),
            ("HKCU:\\Software\\Test", "HKCU:\\Software\\Test"),
            ("Registry::HKEY_USERS\\S-1-5-18", "Registry::HKEY_USERS\\S-1-5-18"),
        ],
    )
    @pytest.mark.parametrize("mode", ["get", "set", "delete_value", "delete_key", "list"])
    def test_hive_becomes_a_provider_path(self, path, expected, mode):
        call = {
            "get": lambda: registry.get_value(path=path, name="V"),
            "set": lambda: registry.set_value(path=path, name="V", value="1"),
            "delete_value": lambda: registry.delete_entry(path=path, name="V"),
            "delete_key": lambda: registry.delete_entry(path=path),
            "list": lambda: registry.list_key(path=path),
        }[mode]
        with patch(EXECUTE_COMMAND_PATH, return_value=("String\nx", 0)) as mock_exec:
            result = call()
        if mode == "delete_key" and expected == "HKCU:\\":
            # Deleting a whole hive is refused (see test_deleting_a_hive_is_refused).
            mock_exec.assert_not_called()
            assert result.startswith("Error:")
            return
        cmd = mock_exec.call_args[0][0]
        assert f"-LiteralPath {ps_quote(expected)}" in cmd
        if mode == "set":
            assert f"New-Item -Path {ps_quote(expected)}" in cmd
        # The answer names the key the way the caller did.
        assert f"[{path}]" in result

    @pytest.mark.parametrize(
        "path",
        [
            "HKCU",
            "HKCU:",
            "HKCU:\\",
            "hkcu\\",
            "HKLM:/",
            "HKEY_CURRENT_USER",
            "HKEY_LOCAL_MACHINE\\",
            "HKCR",
            "HKU:\\",
            "Registry::HKEY_USERS",
            "Registry::HKEY_USERS\\",
            "Microsoft.PowerShell.Core\\Registry::HKEY_CLASSES_ROOT",
        ],
    )
    def test_deleting_a_hive_is_refused(self, path):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            result = registry.delete_entry(path=path)
        mock_exec.assert_not_called()
        assert result.startswith("Error:") and "whole hive" in result

    @pytest.mark.parametrize("path", ["HKCU:\\Software", "Registry::HKEY_USERS\\S-1-5-18"])
    def test_deleting_a_key_under_a_hive_still_works(self, path):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            result = registry.delete_entry(path=path)
        assert "Remove-Item -LiteralPath" in mock_exec.call_args[0][0]
        assert result == f"Registry key [{path}] deleted."

    @pytest.mark.parametrize("path", ["HKCU", "Registry::HKEY_USERS"])
    def test_deleting_a_value_at_a_hive_root_still_works(self, path):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            result = registry.delete_entry(path=path, name="V")
        mock_exec.assert_called_once()
        assert "deleted" in result

    @pytest.mark.parametrize(
        "path",
        [
            "HKCU:\\.",
            "HKCU:\\Software\\..",
            "HKLM:\\SOFTWARE\\.\\..",
            "Registry::HKEY_USERS\\.",
            "HKCU\\Software\\..",
            "HKCU:/Software/../Test",
            "HKEY_CURRENT_USER\\Software\\.\\Test",
        ],
    )
    @pytest.mark.parametrize("mode", ["get", "set", "delete_value", "delete_key", "list"])
    def test_dot_segments_are_refused(self, path, mode):
        # PowerShell resolves "." and ".." in registry paths ("HKCU:\\Software\\.."
        # is HKCU:\\), which would get past the hive-root check on delete.
        call = {
            "get": lambda: registry.get_value(path=path, name="V"),
            "set": lambda: registry.set_value(path=path, name="V", value="1"),
            "delete_value": lambda: registry.delete_entry(path=path, name="V"),
            "delete_key": lambda: registry.delete_entry(path=path),
            "list": lambda: registry.list_key(path=path),
        }[mode]
        with patch(EXECUTE_COMMAND_PATH) as mock_exec:
            result = call()
        mock_exec.assert_not_called()
        assert result.startswith("Error:") and '"." or ".." segment' in result

    @pytest.mark.parametrize("path", ["HKU:\\.DEFAULT\\Control Panel", "HKCU:\\Software\\..x"])
    def test_names_starting_with_a_dot_are_kept(self, path):
        with patch(EXECUTE_COMMAND_PATH, return_value=("", 0)) as mock_exec:
            registry.list_key(path=path)
        mock_exec.assert_called_once()

    @pytest.mark.parametrize(
        "path", ["Software\\MyApp", "C:\\Users\\me\\HKCU\\Software", "HKCUX\\Software", ""]
    )
    @pytest.mark.parametrize("mode", ["get", "set", "delete_key", "list"])
    def test_non_registry_path_is_refused(self, path, mode):
        call = {
            "get": lambda: registry.get_value(path=path, name="V"),
            "set": lambda: registry.set_value(path=path, name="V", value="1"),
            "delete_key": lambda: registry.delete_entry(path=path),
            "list": lambda: registry.list_key(path=path),
        }[mode]
        with patch(EXECUTE_COMMAND_PATH) as mock_exec:
            result = call()
        mock_exec.assert_not_called()
        assert result.startswith("Error:")
        assert "not a registry path" in result
