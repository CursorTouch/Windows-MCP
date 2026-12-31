"""Read-only MCP control ownership status tool."""

from mcp.types import ToolAnnotations

from windows_mcp.desktop.control import get_controller
from windows_mcp.infrastructure.thread_affinity import uia_worker_status


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="ControlStatus",
        description='Report desktop control ownership: state, enabled, policy, idle_timeout_seconds, wait_seconds. idle_timeout_seconds is how long the user must be idle after taking the desktop back before AI may take it again; wait_seconds is the time left. AI control can span calls, but a stalled call loses control after the call lease timeout (default 30 seconds). An interrupted call can report reason=call_lease_timeout. Completed Scroll notches refresh the timer while the lease remains valid. release=true hands the desktop back, so call it when desktop work is done or before waiting on the user. state="disabled" means control coordination is off, not that tools may not act. Settings are read at start-up from config.toml [control], --control* flags or WINDOWS_MCP_CONTROL* and cannot change at runtime.',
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
