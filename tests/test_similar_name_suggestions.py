"""RapidFuzz suggestions must stay close to the old fuzzywuzzy matcher.

App launch and window switch only suggest a name when the score is at least 70.
These cases are the Start menu names from the launch tests, lowercased the same
way the desktop service stores them.
"""

import sys

import pytest

if sys.platform == "win32":
    from windows_mcp.desktop.service import _similar_names
else:
    pytestmark = pytest.mark.skip(reason="Desktop imports Windows-only pywin32 modules")

APPS = [
    app.lower()
    for app in [
        "Calculator",
        "Calendar",
        "File Explorer",
        "Microsoft 365 Copilot",
        "Microsoft Edge",
        "Microsoft Solitaire Collection",
        "Microsoft Store",
        "Notepad",
        "Paint",
        "Photos",
        "Print Management",
        "Remote Desktop Connection",
        "Settings",
        "System Configuration",
        "Task Manager",
        "Windows Defender Firewall with Advanced Security",
        "Windows Media Player Legacy",
        "7-Zip File Manager",
        "7-Zip Help",
        "Adobe Digital Editions",
        "Adobe Photoshop 2026",
        "Chrome Remote Desktop",
        "Developer PowerShell for VS 2022",
        "Discord",
        "Git Bash",
        "Git CMD",
        "Google Chrome",
        "Microsoft Visual Studio Installer",
        "Notepad++",
        "Outlook (classic)",
        "PowerPoint",
        "Visual Studio 2026",
        "Visual Studio Code",
        "VLC media player",
        "Windows PowerShell",
        "Word",
        "Görev Yöneticisi",
        "Hızlı Yardım",
        "Komut İstemi",
        "谷歌浏览器",
        "कैलकुलेटर",
    ]
]

# Most of these match fuzzywuzzy.process.extractBests(..., score_cutoff=70, limit=3).
# calc, discord app, vscode, and 7zip sit just under 70 with the old scorer and
# just over it with RapidFuzz, so those four pick up one extra nearby name.
OLD_SUGGESTIONS = {
    "microsoft excel": [
        "microsoft solitaire collection",
        "microsoft visual studio installer",
        "microsoft edge",
    ],
    "microsoft teams": [
        "microsoft solitaire collection",
        "microsoft visual studio installer",
        "microsoft store",
    ],
    "photoshop": ["photos", "adobe photoshop 2026"],
    "notepad": ["notepad", "notepad++"],
    "chrome": ["chrome remote desktop", "google chrome"],
    "edge": ["microsoft edge"],
    "ms edge": ["microsoft edge"],
    "git": ["adobe digital editions", "git bash", "git cmd"],
    "vlc player": ["windows media player legacy", "vlc media player"],
    "7-zip": ["7-zip file manager", "7-zip help"],
    "calc": ["calculator", "calendar"],
    "calculater": ["calculator"],
    "discord app": ["discord", "word"],
    "vscode": ["visual studio code"],
    "7zip": ["7-zip file manager", "7-zip help"],
    "görev yöneticisi": ["görev yöneticisi"],
    "浏览器": ["谷歌浏览器"],
    "figma": [],
    "tor browser": [],
}


@pytest.mark.parametrize(("query", "expected"), list(OLD_SUGGESTIONS.items()))
def test_suggestions_stay_close_to_the_previous_matcher(query: str, expected: list[str]) -> None:
    assert _similar_names(query, APPS) == expected
