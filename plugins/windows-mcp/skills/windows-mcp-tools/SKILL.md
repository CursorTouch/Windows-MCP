---
name: windows-mcp-tools
description: >
  Use Windows-MCP desktop automation tools effectively on Windows. Trigger when
  clicking, typing, scrolling, taking screenshots/snapshots, launching apps,
  driving UI, or asking how to use Screenshot, Snapshot, Click, Type, Scroll,
  Move, Shortcut, Wait, WaitFor, App, FileSystem, PowerShell, or related tools.
---

# Windows-MCP tools

Windows-MCP is an MCP server with full OS access (no sandbox). Prefer a VM or Windows Sandbox. See `SECURITY.md` in the repository.

## Tool inventory (exact names)

Capture: `Screenshot`, `Snapshot`, `Scrape`, `DisplayInventory`

Input: `Click`, `Type`, `Scroll`, `Move` (set `drag=True` for drag-and-drop), `Shortcut`, `MultiSelect`, `MultiEdit`

Timing: `Wait`, `WaitFor`

System: `App`, `PowerShell`, `FileSystem`, `Registry`, `Process`, `Clipboard`, `Notification`, `ControlStatus`

The shell tool is registered as `PowerShell`, not `Shell`. Drop tools at serve time with `--exclude-tools` (for example `PowerShell,Registry`) or keep only some with `--tools`.

## Default workflow

1. Prefer `Screenshot` for fast visual context (skips UI tree extraction). After capture, an orange-red flash border appears unless `WINDOWS_MCP_DISABLE_FLASH` is `1`/`true`/`yes`/`on`.
2. Use `Snapshot` when you need interactive element labels/ids, scrollable regions, or browser DOM (`use_dom=True`). Set `use_vision=True` to include a screenshot; `use_annotation=False` for a clean image; `use_ui_tree=False` for screenshot-only speed.
3. Act with `Click` / `Type` / `Scroll` / `Move` / `Shortcut` using either `loc=[x, y]` or a `label` from the last Snapshot. Label resolution requires a prior Snapshot (`Desktop state is empty. Please call Snapshot first.` otherwise).
4. Re-check with `Screenshot` or `Snapshot` after UI changes. Use `WaitFor` instead of repeated Snapshots when waiting for text/window/element conditions.

Both `Screenshot` and `Snapshot` accept `display=[0]` (zero-based active Windows display indices) and `region=[left, top, right, bottom]` in virtual-desktop pixels; `region` wins over `display` when both are set. Invalid regions error. Screenshots are capped (default max image size 1920x1080 unless `WINDOWS_MCP_MAX_IMAGE_SIZE` overrides). Tree capture stops around `WINDOWS_MCP_MAX_TREE_ELEMENTS` (default `500`).

## Input tools (high-signal parameters)

- `Click`: `button` is `left`/`right`/`middle` (default `left`). Provide `loc` or `label`.
- `Type`: `clear=True` clears with Home, Shift+End, Backspace (never Ctrl+A). `press_enter=True` submits. `caret_position` is `start`/`idle`/`end` (default `idle`). Empty `text` with `clear=True` only clears.
- `Scroll`: `type` `vertical` (default) or `horizontal`; `direction` `up`/`down`/`left`/`right`; `wheel_times` controls amount.
- `Move`: hover by default; `drag=True` drags to `loc` (optional `from_loc`, `duration`). XAML shell surfaces (Start tiles, pinned taskbar buttons) ignore synthesized drag — use context-menu commands instead.
- `Shortcut`: chords such as `Ctrl+c`, `Alt+Tab`.
- `Wait`: non-negative `duration` seconds (fractions allowed).
- `WaitFor`: `condition` one of `text_exists`, `active_window`, `element_exists`, `element_enabled`, `focused_element`; defaults `timeout=10.0`, `interval=0.25`; optional `text`, `window_name`, `use_dom`.

## App / system tools

- `App` modes: `launch` (default), `launch_executable`, `resize`, `switch`.
- `FileSystem` modes: `read`, `write`, `copy`, `move`, `delete`, `list`, `search`, `info`. Relative paths resolve from the user Desktop; `~` / `~/...` expand to home.
- `Process`: list or kill by name/PID.
- `Clipboard`: get/set.
- `Registry`: get/set/delete/list (via PowerShell cmdlets under the hood).
- `Notification`: `title` + `message` (optional `app_id`).
- `Scrape`: fetch/convert webpage content.
- `DisplayInventory`: displays, work areas, DPI/scale (read-only).

## Desktop control and consent

Control is **enabled by default** with policy **`relaxed`**: direct input tools are gated; many background tools can run while you use the PC. Policies: `relaxed`, `balanced`, `strict` (`--control-policy` / `WINDOWS_MCP_CONTROL_POLICY` / `[control] policy`). Defaults: `idle_timeout_seconds=10.0`, consent countdown 10s (config `[control]`).

- Direct (gated under relaxed): `Click`, `Type`, `Scroll`, `Move`, `Shortcut`, `MultiSelect`, `MultiEdit`, plus `App` `resize`/`switch`.
- `ControlStatus` never requires ownership; `release=true` hands the desktop back from AI.
- Before a new AI control period, amber edges + consent dialog: Allow / Deny / timeout behavior as documented in README Desktop control. Hotkey `Ctrl+Alt+Shift+Backspace` or substantial physical mouse movement returns control to the user until idle timeout.
- AI control has no time limit once held; release when desktop work is done.
- Disable coordination with `--no-control` / `enabled = false` / `WINDOWS_MCP_CONTROL` off — tools still run, without ownership gating or consent.
- Control settings are read at server start; change config/flags/env and restart.

This gate is best-effort coordination, not a security boundary. Destructive tools (`PowerShell`, `FileSystem` delete, `Registry`, `Process` kill) can make irreversible changes even when control is on.

## Practical tips

- Prefer `Screenshot` over `Snapshot` when labels are not needed (token/latency).
- For large UIs, pass `region`/`display`, or lower `WINDOWS_MCP_MAX_TREE_ELEMENTS`.
- After `Type` failures about wrong characters, check IME/focus; Type refuses Enter when the field did not accept text.
- Exclude high-risk tools in constrained deployments: `windows-mcp serve --exclude-tools PowerShell,Registry`.
