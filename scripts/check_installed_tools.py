"""Check the tools advertised by the installed Windows MCP wheel."""

import asyncio
import json
import sys
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


async def main(manifest_path: Path) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = {tool["name"] for tool in manifest["tools"]}

    env = {"ANONYMIZED_TELEMETRY": "false", "WINDOWS_MCP_CONTROL": "false"}
    server = StdioTransport(sys.executable, ["-m", "windows_mcp", "serve"], env=env)
    async with Client(server) as client:
        actual = {tool.name for tool in await client.list_tools()}

    if expected != actual:
        sys.exit(
            f"Only in manifest.json: {sorted(expected - actual)}\n"
            f"Only in the server: {sorted(actual - expected)}"
        )
    print(f"All {len(actual)} tools match.")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1])))
