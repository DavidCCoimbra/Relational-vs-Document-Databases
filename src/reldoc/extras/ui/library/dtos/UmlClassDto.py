from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class UmlClassDto:
    name: str
    package: str
    kind: str
    parents: tuple[str, ...]
    members: tuple[str, ...]
    uses: tuple[str, ...] = field(default=())
