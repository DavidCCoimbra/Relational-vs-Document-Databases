from __future__ import annotations

from abc import abstractmethod
from typing import TYPE_CHECKING, override

from reldoc.framework.etl.batches.BatchWriter import BatchWriter
from reldoc.framework.etl.contracts.ILoader import ILoader

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from reldoc.framework.etl.batches.dtos.TablePlanDto import Row, TablePlanDto
    from reldoc.framework.etl.contracts.TableSet import TableSet


class BatchLoaderBase(ILoader):
    def __init__(self, *, batch_size: int, workers: int) -> None:
        self._writer = BatchWriter(self._write, batch_size=batch_size, workers=workers)
        self._levels: list[list[TablePlanDto]] = []

    @override
    def prepare(self, tables: TableSet) -> None:
        self._create_schema()
        self._levels = self._plan(tables)

    @override
    def load(self) -> Mapping[str, int]:
        return self._writer.write_levels(self._levels)

    @override
    def expected_counts(self, tables: TableSet) -> Mapping[str, int]:
        levels = self._levels or self._plan(tables)
        return {plan.name: len(plan.rows) for level in levels for plan in level}

    @override
    def finish(self) -> None:
        self._refresh_statistics()
        self._levels = []

    @abstractmethod
    def _create_schema(self) -> None: ...

    @abstractmethod
    def _refresh_statistics(self) -> None: ...

    @abstractmethod
    def _plan(self, tables: TableSet) -> list[list[TablePlanDto]]: ...

    @abstractmethod
    def _write(self, name: str, batch: Sequence[Row]) -> None: ...
