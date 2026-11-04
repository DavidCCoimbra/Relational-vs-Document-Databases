from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, override

import pytest

from reldoc.benchmark.ingestion.IngestionBenchmark import IngestionBenchmark
from reldoc.benchmark.ingestion.IngestionReport import IngestionReport
from reldoc.benchmark.ingestion.IngestionSampleDto import IngestionSampleDto
from reldoc.benchmark.ingestion.IngestionSummarizer import IngestionSummarizer
from reldoc.benchmark.ingestion.IngestionTarget import IngestionTarget
from reldoc.benchmark.scheduling.IngestionSchedule import IngestionSchedule
from reldoc.framework.core.config.Target import Target
from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.etl.contracts.ILoader import ILoader
from reldoc.ingestion.mysql.BulkLoad import BulkLoad

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from reldoc.framework.etl.contracts.TableSet import TableSet

# --- IngestionTarget --------------------------------------------------------


def test_a_database_is_named_after_its_target() -> None:
    assert [target.name for target in IngestionTarget.databases()] == [
        t.value for t in Target.all()
    ]


def test_the_bulk_experiment_is_mysql_with_every_shortcut() -> None:
    names = [target.name for target in IngestionTarget.bulk_experiment()]
    assert names[0] == Target.MYSQL.value
    assert names[1:] == [f"{Target.MYSQL}-{bulk}" for bulk in BulkLoad if bulk is not BulkLoad.NONE]


# --- IngestionSummarizer ----------------------------------------------------


def sample(
    target: str, workers: int, seconds: float, *, measured: bool = True
) -> IngestionSampleDto:
    return IngestionSampleDto(0, workers, target, 0, measured, int(seconds * 1e9))


def test_the_speedup_is_against_the_sequential_median() -> None:
    samples = [
        sample("mysql", 1, 10),
        sample("mysql", 1, 12),
        sample("mysql", 4, 5),
        sample("mysql", 4, 7),
        sample("mysql", 4, 99, measured=False),
    ]
    summary = {item.workers: item for item in IngestionSummarizer.summarize(samples)}
    assert summary[1].speedup == 1.0
    assert summary[4].median_s == 6.0
    assert summary[4].speedup == pytest.approx(11 / 6)
    assert summary[4].runs == 2


# --- IngestionBenchmark -----------------------------------------------------


class FakeLoader(ILoader):
    def __init__(self, counts: Mapping[str, int]) -> None:
        self.counts = counts
        self.prepared = False

    @property
    @override
    def target(self) -> Target:
        return Target.MYSQL

    @override
    def prepare(self, tables: TableSet) -> None:
        self.prepared = True

    @override
    def load(self) -> Mapping[str, int]:
        return self.counts

    @override
    def count(self) -> Mapping[str, int]:
        return self.counts

    @override
    def expected_counts(self, tables: TableSet) -> Mapping[str, int]:
        return {"movies": 3}


def report() -> IngestionReport:
    return IngestionReport(datetime.now(UTC), "small", 1, 1, "v", {}, 0.0)


def test_every_load_becomes_a_sample_in_schedule_order() -> None:
    schedule = IngestionSchedule.build(IngestionTarget.databases(), [4], blocks=2, warmup=1, seed=1)
    pauses: list[float] = []
    benchmark = IngestionBenchmark(
        lambda *_: FakeLoader({"movies": 3}), pause_s=0.5, sleep=pauses.append
    )
    result = report()
    benchmark.run(schedule, {}, result)
    assert len(result.samples) == len(schedule) * 2
    assert pauses == [0.5] * len(result.samples)
    assert [s.position for s in result.samples[:2]] == [0, 1]
    assert all(s.database_cpu_s is None for s in result.samples)


def test_a_wrong_count_stops_the_measurement() -> None:
    schedule = IngestionSchedule.build(IngestionTarget.databases(), [], blocks=2, warmup=0, seed=1)
    benchmark = IngestionBenchmark(
        lambda *_: FakeLoader({"movies": 2}), pause_s=0, sleep=lambda _: None
    )
    with pytest.raises(PipelineError, match="wrong counts"):
        benchmark.run(schedule, {}, report())


def test_the_report_file_holds_the_summary(tmp_path: Path) -> None:
    result = report()
    result.samples.append(sample("mysql", 1, 2))
    path = result.write(tmp_path / "manifests")
    assert path.name.startswith("ingestion-small-")
    assert '"speedup": 1.0' in path.read_text(encoding="utf-8")
