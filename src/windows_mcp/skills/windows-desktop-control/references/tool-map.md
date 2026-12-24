# Tool map

One line per tool: what it is for, and what it is not for.

| Tool | Use it for |
|---|---|
| `Screenshot` | Fast look at the desktop, cursor and window summary. |
| `Snapshot` | Desktop state with interactive element labels, scroll areas and browser DOM. |
| `DisplayInventory` | Monitor geometry, DPI and scale. |
| `App` | Launch by Start Menu name, launch an executable with argv, switch to a window, resize it. |
| `Click` | Mouse click by label or coordinates; `clicks=0` hovers. |
| `Type` | Text entry by label or coordinates, optional clear and Enter. |
| `Scroll` | Wheel input at a target, vertical or horizontal. |
| `Move` | Pointer movement and drag and drop. |
| `Shortcut` | Key combinations. |
| `MultiSelect` | Multi-select several items (ctrl or successive clicks). |
| `MultiEdit` | Fill several inputs in one call. |
| `WaitFor` | Block until a UI condition holds. |
| `Wait` | Plain delay. |
| `Clipboard` | Read or write clipboard text, list copied files. |
| `Notification` | Toast to the user. Use sparingly. |
| `PowerShell` | Anything a command does better than a GUI: files, processes, services, network, installs. |
| `FileSystem` | read, write, copy, move, delete, list, search, info. |
| `Registry` | Read and write registry values and keys. |
| `Process` | List or kill processes. |
| `Scrape` | Fetch a page as text, or read the active browser tab's DOM. |
| `ControlStatus` | Who owns the desktop, and release it. |

Prefer the non-GUI tools for correctness and speed. Every GUI step costs a round trip and a screenshot.
