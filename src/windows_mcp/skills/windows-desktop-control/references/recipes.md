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
