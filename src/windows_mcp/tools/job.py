"""Job tool — run a command in the background and read it later."""

from typing import Annotated, Literal

from fastmcp import Context
from mcp.types import ToolAnnotations
from pydantic import Field

from windows_mcp import jobs
from windows_mcp.infrastructure import with_analytics


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="Job",
        description=(
            "Run a command in the background and read it later. Keywords: background, job, "
            'long running, poll, tail, async. mode="start" launches the command and returns a '
            'job id; mode="status" reports state and the output after offset; mode="kill" ends '
            "the job and its child processes. Omit job_id in status to list every job."
        ),
        annotations=ToolAnnotations(
            title="Job",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=True,
        ),
    )
    @with_analytics(get_analytics(), "Job-Tool")
    def job_tool(
        mode: Annotated[
            Literal["start", "status", "kill"],
            Field(
                description=(
                    'mode="start" launches command and returns a job id; mode="status" reports '
                    'state and the output after offset; mode="kill" ends the job and its child '
                    "processes."
                )
            ),
        ],
        command: Annotated[
            str | None,
            Field(description='The PowerShell command to run when mode="start".'),
        ] = None,
        job_id: Annotated[
            str | None,
            Field(
                description=(
                    "The id start returned. Omit it in status to list every job instead of "
                    "reading one."
                )
            ),
        ] = None,
        offset: Annotated[
            int,
            Field(
                description=(
                    "Byte offset already read. Pass the next offset the previous status "
                    "returned to read only what is new."
                )
            ),
        ] = 0,
        ctx: Context = None,
    ) -> str:
        try:
            if mode == "start":
                if not command:
                    raise ValueError('mode="start" needs command')
                return jobs.service.start_job(command)
            if mode == "status":
                if not job_id:
                    return jobs.service.list_jobs()
                return jobs.service.job_status(job_id, offset=offset)
            if mode == "kill":
                if not job_id:
                    raise ValueError('mode="kill" needs job_id')
                return jobs.service.kill_job(job_id)
            raise ValueError('mode must be "start", "status" or "kill"')
        except ValueError:
            raise
        except Exception as e:
            raise RuntimeError(f"Job error: {e}") from e
