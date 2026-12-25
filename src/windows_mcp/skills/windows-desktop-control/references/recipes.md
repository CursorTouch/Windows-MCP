# Recipes

## Launch an application and use it

1. `App(mode="launch", name="Notepad")`
2. `WaitFor(condition="active_window", window_name="Notepad")`
3. `Snapshot()` and read the label of the document area or menu you need.
4. `Type(text="...", label=<label>)`, then `Shortcut(shortcut="ctrl+s")`.
5. `WaitFor(condition="element_exists", window_name="Save As")` before touching the dialog.

## Verify an action instead of guessing

1. Act.
2. `WaitFor(condition="element_enabled", text="OK")` or a condition on the expected change.
3. Take one `Screenshot` and stop. If the state did not change, re-snapshot and re-read the labels rather than repeating the same click.

## Read a value out of a dialog or list

1. `Snapshot(region=[l, t, r, b])` around the region, or `Snapshot(use_dom=True)` for a page.
2. Take the text from the tree; only fall back to reading the screenshot image when the control exposes nothing.
3. Do not click to "check" a value you can read.

## Work a multi-field form

```
Snapshot()                                  # get labels
MultiEdit(labels=[[12, "Alice"], [13, "alice@example.com"]])
Click(label=<submit>)
WaitFor(condition="text_exists", text="Saved")
```

## Recover from a stale label

Labels come from the last Snapshot. If a click fails or the UI has moved, take a fresh `Snapshot` and use the new label; never reuse an old label against a changed window.

## Hand the desktop back

Call `ControlStatus(release=true)` when the GUI work is done, and always before waiting on a person to do something by hand.

## Read the system with PowerShell

There are no separate tools for event logs, printers, services or shares: `PowerShell` reads them. End a command with `Select-Object` so the answer stays short, and raise `max_output` only when it was cut.

Event logs:

```
PowerShell(command="Get-WinEvent -LogName System -MaxEvents 20 | Select-Object TimeCreated, Id, LevelDisplayName, ProviderName, Message")
PowerShell(command="Get-WinEvent -FilterHashtable @{LogName='System'; Level=2; StartTime=(Get-Date).AddDays(-7)} -MaxEvents 50 | Select-Object TimeCreated, Id, ProviderName, Message")
PowerShell(command="Get-WinEvent -ListLog * -ErrorAction SilentlyContinue | Where-Object RecordCount -gt 0 | Select-Object LogName, RecordCount")
```

`Level` is 1 critical, 2 error, 3 warning, 4 information. A filter that matches nothing is an error ("No events were found"), not an empty answer.

Printers:

```
PowerShell(command="Get-Printer | Select-Object Name, DriverName, PortName, PrinterStatus")
PowerShell(command="Get-CimInstance Win32_Printer -Filter 'Default=True' | Select-Object Name")
PowerShell(command="Get-Printer | ForEach-Object { Get-PrintJob -PrinterName $_.Name }")
```

Services:

```
PowerShell(command="Get-Service -Name Spooler | Select-Object Name, Status, StartType")
PowerShell(command="Get-CimInstance Win32_Service -Filter \"Name='Spooler'\" | Select-Object Name, State, StartMode, PathName, StartName")
PowerShell(command="Get-CimInstance Win32_Service -Filter \"StartMode='Auto' AND State<>'Running'\" | Select-Object Name, State")
```

Shares and network drives:

```
PowerShell(command="Get-SmbShare | Select-Object Name, Path, Description")
PowerShell(command="Get-SmbMapping | Select-Object LocalPath, RemotePath, Status")
PowerShell(command="Get-PSDrive -PSProvider FileSystem | Select-Object Name, Root, DisplayRoot")
```

Who is signed in: `PowerShell(command="(Get-CimInstance Win32_ComputerSystem).UserName")`.

## Change the system with PowerShell

These change the PC, and changing a service needs an elevated server. Ask the user first unless they already agreed, and read the state back afterwards with the commands above.

- Services: `Restart-Service -Name <name>`, `Stop-Service`, `Start-Service`, `Set-Service -Name <name> -StartupType Manual`.
- Printers: `Remove-PrintJob -PrinterName <printer> -ID <id>` for a stuck job.
- Network drives: `New-SmbMapping -LocalPath 'Z:' -RemotePath '\\server\share'`, `Remove-SmbMapping -LocalPath 'Z:'`.
- Lock the PC: `rundll32.exe user32.dll,LockWorkStation`. The desktop cannot be controlled again until the user signs in.
