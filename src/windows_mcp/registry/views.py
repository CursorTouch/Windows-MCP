"""
Data models and constants for registry operations.
"""

from typing import Literal

# Registry value types accepted by Set-ItemProperty -Type.
ALLOWED_REGISTRY_TYPES = frozenset(
    {
        "String",
        "ExpandString",
        "Binary",
        "DWord",
        "MultiString",
        "QWord",
    }
)

# Default character budget for one list-mode answer; 0 disables the cap.
DEFAULT_LIST_MAX_OUTPUT = 20_000

RegistryType = Literal[
    "String",
    "ExpandString",
    "Binary",
    "DWord",
    "MultiString",
    "QWord",
]
