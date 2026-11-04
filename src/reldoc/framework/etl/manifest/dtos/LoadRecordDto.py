from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from reldoc.framework.core.config.enums.Target import Target


@dataclass(frozen=True, slots=True)
class LoadRecordDto:
    target: Target
    load_round: int
    rows_written: Mapping[str, int]
    counts_after: Mapping[str, int]
    counts_expected: Mapping[str, int]
    elapsed_ns: int
