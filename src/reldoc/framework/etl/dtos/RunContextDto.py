from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from reldoc.framework.core.config.enums.Target import Target

if TYPE_CHECKING:
    from collections.abc import Mapping

    from reldoc.framework.core.config.enums.DataLevel import DataLevel


@dataclass(frozen=True, slots=True)
class RunContextDto:
    seed: int
    level: DataLevel
    code_version: str
    workers: int = 1
    session: str = ""
    batch_sizes: Mapping[Target, int] = field(default_factory=dict[Target, int])
