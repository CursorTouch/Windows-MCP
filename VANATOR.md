# VANATOR fork of Windows-MCP

This fork backs VANATOR's desktop control. VANATOR (a T3 Code fork) launches it as a
stdio MCP child process and never exposes it to agents directly; every call passes
VANATOR's own permission checkpoint and approval flow first.

- Upstream: https://github.com/CursorTouch/Windows-MCP (MIT)
- Base: `2c1c2acaf9ffd5e0199944ba957bcab659aedffa` (v0.9.1 + 8 upstream commits, 2026-12-05)
- Branch: `vanator`. `main` tracks upstream untouched.

## Changes from upstream (kept minimal)

| Change | Why |
|---|---|
| Telemetry is opt-in: PostHog starts only when `ANONYMIZED_TELEMETRY=true` (upstream: on unless `false`) | No data leaves the machine by default |
| `VanatorResolveApp` and `VanatorResolveTarget` (`tools/vanator.py`), read-only, VANATOR-internal (D3) | VANATOR's checkpoint must know the real target before it asks the user: the exact Start Menu entry and executable, the foreground window, and the element, window and password flag under each point |
| `App(mode="launch", app_id=...)` launches only if the exact name still maps to that AppID; `App(mode="switch"\|"resize", window_handle=...)` acts on exactly that window (D3) | Upstream fuzzy-matches names (score cutoff 70), so "Command Promp" launched Command Prompt. What the user approves is what runs |

## How VANATOR runs it (D1, no code change needed)

- `serve --transport stdio --config <VANATOR-owned config.toml> --exclude-tools PowerShell,Process,FileSystem,Registry,Scrape`.
  The explicit `--config` keeps `~/.windows-mcp/config.toml` from re-enabling tools, and VANATOR
  removes every `WINDOWS_MCP_*`, `POSTHOG_*` and `ANONYMIZED_TELEMETRY` variable from the child's
  environment (`WINDOWS_MCP_TOOLS` would otherwise override the exclusions).
- Consent: control stays on (ownership indicator, takeover chord, input protection, idle wait).
  The config sets `[control] consent_countdown_seconds = 0`, which turns off only the Tk countdown
  prompt; with it off, a call made while the person is using the desktop is refused instead of
  asking. VANATOR's approval card asks for each action instead.
- Install: `uv sync --locked --no-dev --no-editable --python 3.14` on a checkout of the pinned
  commit, with Python and the environment inside VANATOR's tools folder.

## Verified on Windows 10 (2026-12-08, Python 3.14.10, uv 0.13.13)

- Test suite: 2245 passed, 10 skipped.
- Hard-killing the parent (`taskkill /F`, no tree kill) with the server idle, after a tool call,
  and during a 40 s `Wait` call: the whole tree (`windows-mcp.exe` launcher and both `python.exe`)
  exited within 0.4 s, with and without `--no-control`. No Job Object is needed.

Not changed yet:
- Arabic / IME typing fallback (upstream issue #655), only if it reproduces in D3.

## Updating

Rebase `vanator` onto a reviewed upstream commit, re-run the tests, and update the pinned
SHA in VANATOR together with this file.
