"""Countdown prompt shown before AI starts a new desktop control period.

The dialog runs in its own process: Tk needs a thread that owns its interpreter,
and a crash or hang there must not take the MCP server with it. Run as a script,
this file shows the dialog and reports the answer as its exit status, so the
child never writes to a stream shared with the stdio transport.
"""

import subprocess
import sys
import threading

# Distinct from 0/1, which a crashed interpreter can also return.
_EXIT_CODES = {"allow": 10, "deny": 11, "timeout": 12}
# The words, in English as the code registers them; a translation overrides them.
_TEXT = {
    "consent_title": "AI is about to take control of this computer",
    "consent_note": "If you keep using the computer without answering, you stay in control.",
    "consent_countdown": "Starting in {seconds} s",
    "consent_countdown_deny": "Denying in {seconds} s",
    "consent_allow": "Allow now",
    "consent_deny": "Deny",
}
# Segoe UI has no letters beyond Latin, so a translated dialog asks for a family
# that has them; a missing family lets Tk fall back instead of showing boxes.
_FAMILIES = {
    "zh-CN": "Microsoft YaHei",
    "zh-TW": "Microsoft JhengHei",  # The smaller set of traditional forms.
    "ja": "Yu Gothic UI",
    "ko": "Malgun Gothic",
}
_lock = threading.Lock()
_process: subprocess.Popen | None = None


def ask(seconds: int, on_timeout: str = "allow") -> str:
    """Show the prompt and return allow, deny, timeout or error.

    *on_timeout* only picks the countdown wording; the caller applies the setting.
    """
    global _process
    try:
        from windows_mcp import language as text_language
    except ImportError:  # No installed package: the dialog keeps its English.
        text_language = None

    with _lock:
        if _process is not None and _process.poll() is None:
            _process.kill()  # A cancelled request left its prompt open.
        process = _process = subprocess.Popen(
            # -I: never import modules from the user's working directory.
            # The tag travels to the child, which cannot see the server's setting.
            [
                sys.executable,
                "-I",
                __file__,
                str(seconds),
                text_language.gui_tag() if text_language else "",
                on_timeout,
            ],
            # stdio transport: never share the MCP pipes.
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    try:
        code = process.wait(timeout=seconds + 15)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        return "error"
    return next((answer for answer, value in _EXIT_CODES.items() if value == code), "error")


def _text(tag: str) -> dict[str, str]:
    """The dialog's words for a tag, English where the language is untranslated."""
    text = dict(_TEXT)
    try:
        from windows_mcp import language as text_language
    except ImportError:  # The isolated child may not see an installed package.
        return text
    text.update(text_language.gui_text(tag))
    return text


def _button_width(*labels: str) -> int:
    """Width in character cells for buttons that must show every label in full.

    Tk clips a label wider than the button, so the width follows the longest
    translation ("Autoriser maintenant" is far wider than "Allow now"). Chinese,
    Japanese and Korean characters take two cells. English keeps the old 12.
    """
    return max(12, *(sum(2 if ord(c) > 0x2E7F else 1 for c in label) + 2 for label in labels))


def _countdown(pattern: str, seconds: int, key: str = "consent_countdown") -> str:
    """The countdown line; a translation that mistypes its placeholder still reads."""
    try:
        return pattern.format(seconds=seconds)
    except KeyError, IndexError, ValueError:
        return _TEXT[key].format(seconds=seconds)


def _show(seconds: int, tag: str, on_timeout: str = "allow") -> str:
    import ctypes
    import tkinter as tk

    text = _text(tag)
    countdown_key = "consent_countdown_deny" if on_timeout == "deny" else "consent_countdown"
    family = _FAMILIES.get(tag) or _FAMILIES.get(tag.split("-")[0].lower(), "Segoe UI")

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # Sharp text on scaled displays.
    except Exception:
        pass
    answer = "timeout"
    root = tk.Tk()

    def finish(value: str) -> None:
        nonlocal answer
        answer = value
        root.destroy()

    root.title("Windows-MCP")
    root.attributes("-topmost", True)
    root.resizable(False, False)
    root.configure(padx=28, pady=22)
    root.protocol("WM_DELETE_WINDOW", lambda: finish("deny"))
    tk.Label(root, text=text["consent_title"], font=(family, 14, "bold")).pack()
    countdown = tk.Label(root, font=(family, 11))
    countdown.pack(pady=(8, 2))
    tk.Label(
        root,
        text=text["consent_note"],
        font=(family, 9),
        fg="#555555",
    ).pack(pady=(0, 14))
    buttons = tk.Frame(root)
    buttons.pack()
    # takefocus=0: answer by click only, so no key is still held when control begins.
    labels = (text["consent_allow"], text["consent_deny"])
    width = _button_width(*labels)
    for label, value in zip(labels, ("allow", "deny")):
        tk.Button(
            buttons,
            text=label,
            width=width,
            takefocus=0,
            font=(family, 10),
            command=lambda value=value: finish(value),
        ).pack(side="left", padx=8)

    def tick(left: int) -> None:
        if left <= 0:
            finish("timeout")
            return
        countdown.configure(text=_countdown(text[countdown_key], left, countdown_key))
        root.after(1000, tick, left - 1)

    tick(seconds)
    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2
    y = (root.winfo_screenheight() - root.winfo_reqheight()) // 3
    root.geometry(f"+{x}+{y}")
    root.mainloop()
    return answer


if __name__ == "__main__":
    sys.exit(_EXIT_CODES[_show(int(sys.argv[1]), *sys.argv[2:4])])
