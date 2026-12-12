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

# Maximum values and sub-keys one list call shows. The answer says how many were
# hidden; get mode still reads any single value in full.
MAX_LIST_ITEMS = 200

RegistryType = Literal[
    "String",
    "ExpandString",
    "Binary",
    "DWord",
    "MultiString",
    "QWord",
]
