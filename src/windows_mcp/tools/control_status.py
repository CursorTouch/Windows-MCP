"""Read-only MCP control ownership status tool."""

from mcp.types import ToolAnnotations

from windows_mcp.desktop.control import get_controller
from windows_mcp.infrastructure.thread_affinity import uia_worker_status


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="ControlStatus",
        description='Get the desktop control owner (state), enabled, policy, idle_timeout_seconds and wait_seconds. state="disabled" (enabled=false) means control coordination is turned off, not that AI may not act: every listed tool (including Click, Type and Shortcut when enabled) still works, just without ownership gating, the consent prompt or user-takeover detection, and there is nothing to take or release. AI control has no time limit: once AI has the desktop it keeps it until the user takes over or release=true hands it back, so release when the desktop work is done or before waiting on the user. idle_timeout_seconds is a different setting: after the user takes the desktop back, AI may take it again only once the user has been idle that many seconds; wait_seconds is the time left. These settings are read when the server starts and cannot be changed at runtime: set them in the [control] table of ~/.windows-mcp/config.toml (enabled, policy, idle_timeout_seconds), with the serve options --control/--no-control, --control-policy and --control-idle-timeout, or with WINDOWS_MCP_CONTROL, WINDOWS_MCP_CONTROL_POLICY and WINDOWS_MCP_CONTROL_IDLE_TIMEOUT, then restart the server.',
        annotations=ToolAnnotations(
            title="ControlStatus",
            readOnlyHint=False,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    def control_status_tool(release: bool = False) -> dict:
        controller = get_controller()
        status = controller.release() if release else controller.status()
        worker = uia_worker_status()
        return {
            **status,
            "ui_busy": worker["busy"],
            "uia_worker": worker,
        }
