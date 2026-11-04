from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.etl.quality.Severity import Severity


@dataclass(frozen=True, slots=True)
class CheckResultDto:
    check: str
    passed: bool
    detail: str
    severity: Severity
