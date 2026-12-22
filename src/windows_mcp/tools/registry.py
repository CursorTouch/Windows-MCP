"""Registry tool — Windows Registry operations."""

from typing import Literal

from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics
from windows_mcp import registry
from windows_mcp.registry import RegistryType
from windows_mcp.registry.views import DEFAULT_LIST_MAX_OUTPUT
from fastmcp import Context


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name='Registry',
        description='Read and write the Windows Registry. Keywords: regedit, registry key, HKEY, HKCU, HKLM, Windows settings, registry value. Use mode="get" to read a value (the answer names its type and shows it as stored, in the form set takes: ExpandString keeps its %VARIABLES%, Binary is .reg hex), mode="set" to create/update a value, mode="delete" to remove a value or key, mode="list" to list values and sub-keys under a path. mode="list" caps its answer at max_output characters (default 20,000; 0 disables the cap); when the answer is cut, it shows the first and last characters and says how much was omitted and how to raise max_output. For type="Binary", value lists bytes in decimal or 0x hex separated by commas or spaces ("1, 2, 0xff"), or in .reg notation ("hex:01,02,ff"); for type="MultiString", put each string on its own line. Paths use PowerShell format (e.g. "HKCU:\\Software\\MyApp", "HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion"). "HKCU\\Software\\MyApp" and "HKEY_CURRENT_USER\\Software\\MyApp" are accepted too; paths that do not start with a hive are refused, and mode="delete" without name refuses a whole hive.',
        annotations=ToolAnnotations(
            title="Registry",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Registry-Tool")
    def registry_tool(
        mode: Literal['get', 'set', 'delete', 'list'],
        path: str,
        name: str | None = None,
        value: str | None = None,
        type: RegistryType = 'String',
        max_output: int = DEFAULT_LIST_MAX_OUTPUT,
        ctx: Context = None,
    ) -> str:
        try:
            if mode == 'get':
                if name is None:
                    return 'Error: name parameter is required for get mode.'
                return registry.get_value(path=path, name=name)
            elif mode == 'set':
                if name is None:
                    return 'Error: name parameter is required for set mode.'
                if value is None:
                    return 'Error: value parameter is required for set mode.'
                return registry.set_value(path=path, name=name, value=value, reg_type=type)
            elif mode == 'delete':
                return registry.delete_entry(path=path, name=name)
            elif mode == 'list':
                return registry.list_key(path=path, max_output=max_output)
            else:
                return 'Error: mode must be "get", "set", "delete", or "list".'
        except Exception as e:
            raise
