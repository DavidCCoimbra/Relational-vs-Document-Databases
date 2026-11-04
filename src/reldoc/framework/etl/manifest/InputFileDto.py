from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class InputFileDto:
    source: str
    path: str
    sha256: str
