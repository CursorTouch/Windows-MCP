"""Registry tool — Windows Registry operations."""

from typing import Literal

from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics
from windows_mcp import registry
from windows_mcp.registry import RegistryType
from fastmcp import Context


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name='Registry',
        description='Read or write the Windows registry. Keywords: registry, regedit, HKEY, HKCU, HKLM, settings, value. Modes get, set, delete and list. Paths use PowerShell form such as HKCU:\\Software\\MyApp. Binary values accept decimal or 0x bytes or .reg notation; MultiString takes one string per line.',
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
                return registry.list_key(path=path)
            else:
                return 'Error: mode must be "get", "set", "delete", or "list".'
        except Exception as e:
            raise
