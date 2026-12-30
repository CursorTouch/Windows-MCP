"""Opt-in selection of existing windows by executable name."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ApplicationScope:
    """Match executable basenames exactly, ignoring case. Exclusions take priority."""

    allow: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.allow and not self.exclude:
            raise ValueError("[applications] requires a nonempty allow or exclude list")
        for key in ("allow", "exclude"):
            names = getattr(self, key)
            for name in names:
                if (
                    name != name.strip()
                    or not name.casefold().endswith(".exe")
                    or len(name) <= 4
                    or any(c in name for c in '/\\:*?"<>|')
                    or not name.isprintable()
                ):
                    raise ValueError(f"applications.{key} expects executable names like Editor.exe")
            object.__setattr__(self, key, tuple(name.casefold() for name in names))

    def permits(self, process_name: str) -> bool:
        """Skip windows whose process cannot be identified, even with exclusions only."""
        name = (process_name or "").casefold()
        return bool(name) and name not in self.exclude and (not self.allow or name in self.allow)
