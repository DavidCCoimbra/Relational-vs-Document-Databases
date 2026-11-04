from __future__ import annotations

from reldoc.benchmark.analytics.AnalyticsCallDto import AnalyticsCallDto
from reldoc.benchmark.analytics.AnalyticsMeasurement import AnalyticsMeasurement
from reldoc.framework.core.config.Target import Target


def test_the_summary_leaves_the_warmup_out() -> None:
    calls = [
        AnalyticsCallDto(
            Target.MYSQL, 0, measured=False, elapsed_ms=999.0, database_cpu_ms=None, rows=30
        ),
        *(
            AnalyticsCallDto(
                Target.MYSQL, i, measured=True, elapsed_ms=float(i), database_cpu_ms=2.0, rows=30
            )
            for i in range(1, 6)
        ),
    ]
    (summary,) = AnalyticsMeasurement.summarize(calls)
    assert summary.target is Target.MYSQL
    assert summary.runs == 5
    assert (summary.p50_ms, summary.min_ms, summary.max_ms) == (3.0, 1.0, 5.0)
    assert summary.database_cpu_ms == 2.0


def test_unknown_database_cpu_stays_unknown() -> None:
    calls = [
        AnalyticsCallDto(
            Target.MONGO, 0, measured=True, elapsed_ms=1.0, database_cpu_ms=None, rows=30
        )
    ]
    (summary,) = AnalyticsMeasurement.summarize(calls)
    assert summary.database_cpu_ms is None
