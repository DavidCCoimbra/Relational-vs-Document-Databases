from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.benchmark.analytics.AnalyticsSummaryDto import AnalyticsSummaryDto


@dataclass(frozen=True, slots=True)
class AnalyticsOutcomeDto:
    summaries: list[AnalyticsSummaryDto]
    report_path: Path
