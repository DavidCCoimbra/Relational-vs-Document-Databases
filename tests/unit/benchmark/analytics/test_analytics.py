from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from reldoc.benchmark.analytics.AnalyticsCallDto import AnalyticsCallDto
from reldoc.benchmark.analytics.AnalyticsMeasurement import AnalyticsMeasurement
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.framework.core.config.Target import Target

if TYPE_CHECKING:
    from collections.abc import Callable

    import pytest

MODULE = AnalyticsMeasurement.__module__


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


def recorder(order: list[Target], target: Target) -> Callable[[], list[object]]:
    def call() -> list[object]:
        order.append(target)
        return []

    return call


def test_each_call_alternates_which_database_goes_first(monkeypatch: pytest.MonkeyPatch) -> None:
    order: list[Target] = []
    kits = []
    for target in Target.all():
        kit = MagicMock(target=target)
        kit.store.return_value.ratings_per_year.side_effect = recorder(order, target)
        kits.append(kit)
    report = MagicMock(path=Path("report.json"), body={})
    monkeypatch.setattr(f"{MODULE}.MeasurementReport", MagicMock(return_value=report))
    report.__enter__.return_value = report
    monkeypatch.setattr(DatabaseCpuMeter, "for_target", lambda *_: lambda: None)

    AnalyticsMeasurement(MagicMock(kits=kits), runs=2, warmup=0).run()

    first, second = Target.all()
    assert order == [first, second, second, first]
