from __future__ import annotations

from typing import TYPE_CHECKING, override
from unittest.mock import MagicMock

from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.ingestion.batch.BatchLoaderBase import BatchLoaderBase

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from reldoc.framework.etl.batches.dtos.TablePlanDto import Row
    from reldoc.framework.etl.contracts.ILoadObserver import ILoadObserver
    from reldoc.framework.etl.contracts.TableSet import TableSet


class FakeLoader(BatchLoaderBase):
    def __init__(self, observer: ILoadObserver | None = None) -> None:
        super().__init__(batch_size=2, workers=1, observer=observer)
        self.schemas = 0
        self.plans = 0
        self.batches: list[tuple[str, int]] = []
        self.refreshed = False

    @property
    @override
    def target(self) -> Target:
        return Target.MYSQL

    @override
    def count(self) -> Mapping[str, int]:
        return {}

    @override
    def _create_schema(self) -> None:
        self.schemas += 1

    @override
    def _refresh_statistics(self) -> None:
        self.refreshed = True

    @override
    def _plan(self, tables: TableSet) -> list[list[TablePlanDto]]:
        self.plans += 1
        return [[TablePlanDto("a", [{"id": i} for i in range(3)])], [TablePlanDto("b", [])]]

    @override
    def _write(self, name: str, batch: Sequence[Row]) -> None:
        self.batches.append((name, len(batch)))


def test_prepare_creates_the_schema_and_plans_the_rows() -> None:
    loader = FakeLoader()

    loader.prepare({})

    assert (loader.schemas, loader.plans) == (1, 1)
    assert loader.batches == []


def test_load_writes_the_planned_rows_in_batches() -> None:
    loader = FakeLoader()
    loader.prepare({})

    written = loader.load()

    assert written == {"a": 3, "b": 0}
    assert loader.batches == [("a", 2), ("a", 1)]


def test_expected_counts_reuse_the_plan_made_in_prepare() -> None:
    loader = FakeLoader()
    loader.prepare({})

    assert loader.expected_counts({}) == {"a": 3, "b": 0}
    assert loader.plans == 1


def test_expected_counts_plan_on_their_own_without_prepare() -> None:
    loader = FakeLoader()

    assert loader.expected_counts({}) == {"a": 3, "b": 0}
    assert loader.schemas == 0


def test_finishing_refreshes_statistics_and_lets_the_plan_go() -> None:
    batch_loader = FakeLoader()
    batch_loader.prepare({})

    batch_loader.finish()

    assert batch_loader.refreshed is True
    batch_loader.expected_counts({})
    assert batch_loader.plans == 2, "the plan was let go, so it is made again"


def test_the_observer_sees_the_plan_and_every_batch() -> None:
    events: list[tuple[str, str, int]] = []
    observer = MagicMock()
    observer.planned.side_effect = lambda _target, table, rows: events.append(("plan", table, rows))
    observer.written.side_effect = lambda _target, table, rows: events.append(
        ("wrote", table, rows)
    )
    loader = FakeLoader(observer=observer)
    loader.prepare({})

    loader.load()

    assert events == [("plan", "a", 3), ("plan", "b", 0), ("wrote", "a", 2), ("wrote", "a", 1)]


def test_without_an_observer_no_callback_runs_inside_the_timed_load() -> None:
    assert FakeLoader()._writer._written is None
