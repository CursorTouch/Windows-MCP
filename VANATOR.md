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

Not changed yet, decided by VANATOR's D1/D3 tests:
- Desktop-control consent popup / indicator / takeover chord (`--control/--no-control`).
- Arabic / IME typing fallback (upstream issue #655), only if it reproduces.

## Updating

Rebase `vanator` onto a reviewed upstream commit, re-run the tests, and update the pinned
SHA in VANATOR together with this file.
