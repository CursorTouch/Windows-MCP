from typing import Set

AVOIDED_APPS: Set[str] = set(["AgentUI"])

EXCLUDED_APPS: Set[str] = set(
    [
        "Progman",
        "Shell_TrayWnd",
        "Shell_SecondaryTrayWnd",
        "Microsoft.UI.Content.PopupWindowSiteBridge",
        "Windows.UI.Core.CoreWindow",
    ]
)
