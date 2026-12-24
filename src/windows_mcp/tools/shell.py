"""PowerShell tool — shell/command execution."""

import asyncio
from functools import partial

from mcp.types import ToolAnnotations
from windows_mcp.desktop.utils import as_bool
from windows_mcp.infrastructure import with_analytics
from windows_mcp.powershell import COMMAND_TIMED_OUT, PowerShellExecutor
from windows_mcp.powershell.jobs import job_status, kill_job, list_jobs, start_job
from windows_mcp.powershell.output import cap_output, join_streams
from windows_mcp.tools._shell_progress import run_with_progress
from fastmcp import Context


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="PowerShell",
        description="Run a PowerShell command. Keywords: shell, run, execute, cmd, terminal, script, background, job, poll. Ask the user before commands that disturb their desktop, unless they already agreed. Output beyond max_output is cut to its head and tail with a marker saying how much was omitted. A timeout reports 'Status Code: timed out' and includes whatever was printed; it ends the console programs the command started, not GUI programs launched to run on their own. Set background=True to start a detached job and return its job_id; job_id alone shows the head and tail of its log, job_id with offset pages through it (pass the next offset from the previous answer), list jobs by omitting command and job_id, or end it with job_id and kill=True.",
        annotations=ToolAnnotations(
            title="PowerShell",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=True,
        ),
    )
    @with_analytics(get_analytics(), "Powershell-Tool")
    async def powershell_tool(
        command: str | None = None,
        timeout: int = 30,
        max_output: int = 20000,
        background: bool | str = False,
        job_id: str | None = None,
        offset: int | None = None,
        kill: bool | str = False,
        ctx: Context = None,
    ) -> str:
        background_enabled = as_bool(background, "background")
        kill_enabled = as_bool(kill, "kill")
        if job_id is not None:
            if background_enabled:
                return "Error: background=True cannot be combined with job_id."
            if command is not None:
                return "Error: command cannot be combined with job_id."
            if offset is not None and offset < 0:
                return "Error: offset must be zero or greater."
            if kill_enabled:
                return await asyncio.to_thread(kill_job, job_id)
            return await asyncio.to_thread(
                job_status, job_id, offset=offset, max_output=max_output
            )
        if kill_enabled:
            return "Error: kill=True requires job_id."
        if background_enabled:
            if not command:
                return "Error: background=True requires command."
            return await asyncio.to_thread(start_job, command)
        if command is None:
            return await asyncio.to_thread(list_jobs)

        # Async so progress notifications go out from the event loop while the
        # command blocks a worker thread (#579); without a progressToken this
        # is the same worker-thread call with_analytics used to make.
        # stderr is shown whatever the status: a cmdlet that fails halfway
        # through a script leaves the exit code at 0.
        combine = partial(join_streams, max_output=max_output)
        execute = partial(PowerShellExecutor.execute_command, combine=combine)
        response, status_code = await run_with_progress(
            ctx, execute, command, timeout, timeout=timeout
        )
        status_text = "timed out" if status_code == COMMAND_TIMED_OUT else status_code
        return f"Response: {cap_output(response, max_output)}\nStatus Code: {status_text}"
