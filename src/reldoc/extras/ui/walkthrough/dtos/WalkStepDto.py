from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class WalkStepDto:
    node: str
    layer: str
    what: str
    why: str
    code: str | None = None
    """`module:Qualified.name` of the method that does it, shown next to the step."""
