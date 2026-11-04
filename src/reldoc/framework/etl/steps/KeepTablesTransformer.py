from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.framework.etl.contracts.RunContext import RunContext
    from reldoc.framework.etl.contracts.TableSet import TableSet


class KeepTablesTransformer(ITransformer):
    """Last step: only the clean tables go on to the Parquet, never the intermediate ones."""

    def __init__(self, names: Sequence[str]) -> None:
        self._names = list(names)

    @property
    @override
    def name(self) -> str:
        return "keep_tables"

    @override
    def transform(self, tables: TableSet, context: RunContext) -> TableSet:
        return {name: tables[name] for name in self._names}
