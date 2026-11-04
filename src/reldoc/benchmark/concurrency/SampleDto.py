from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SampleDto:
    kind: str
    elapsed_ns: int
