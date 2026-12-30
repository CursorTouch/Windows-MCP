"""Output handling shared by PowerShell commands and background jobs."""


def cap_output(text: str, max_output: int, *, advice: str | None = None) -> str:
    """Keep the head and the tail of *text* when it exceeds *max_output* chars.

    MCP clients cap the size of a tool result and pass none of it to the model
    when the cap is exceeded, so a command that printed hundreds of
    kilobytes returned nothing usable. Keeping both ends preserves the leading
    progress and the trailing errors and summary, where the useful information
    usually lives — the tail gets the larger share.
    """
    if max_output <= 0 or len(text) <= max_output:
        return text
    if max_output < 5:
        return text[:max_output]

    hint = advice or (
        "Re-run the command writing its output to a file (for example "
        "'... | Out-File -Encoding utf8 <path>') and read that file in parts with "
        "the FileSystem tool's offset/limit, or raise max_output (0 disables "
        "capping)."
    )

    def make_marker(omitted: int) -> str:
        return (
            f"\n...[Output truncated: {omitted:,} of {len(text):,} characters omitted. "
            f"{hint}]...\n"
        )

    # Using the largest possible omission count gives an upper bound on the
    # marker length; the final marker can only be shorter.
    marker = make_marker(len(text))
    if len(marker) + 2 > max_output:
        marker = "..."
    budget = max_output - len(marker)
    head = max(budget * 2 // 5, 1)
    tail = budget - head
    if marker != "...":
        marker = make_marker(len(text) - head - tail)
    return text[:head] + marker + text[-tail:]


def join_streams(stdout: str, stderr: str, max_output: int) -> str:
    """Return *stdout* and then *stderr*, or the only one of them that has text.

    The two are read from separate pipes, so the order in which their lines were
    written is not known. The marker says which lines went to stderr: not all of
    them are errors, as many programs write notes and progress there.

    stderr gets the room that stdout leaves in *max_output*, and at least a quarter
    of it. A search that runs into many protected folders can print more errors than
    results, and they must not push the results out of the answer.
    """
    # An older wsl.exe writes its own messages as UTF-16, which leaves a NUL after each letter.
    stderr = stderr.replace("\0", "")
    # A progress bar redraws its line with carriage returns: keep only its last state.
    stderr = "\n".join(line.rstrip("\r").rpartition("\r")[2] for line in stderr.split("\n"))
    if not stdout.strip():
        return stderr or stdout
    if not stderr.strip():
        return stdout
    stdout = f"{stdout.rstrip()}\n[stderr]\n"
    room = max(max_output - len(stdout), max_output // 4)
    return stdout + cap_output(stderr.rstrip(), room)
