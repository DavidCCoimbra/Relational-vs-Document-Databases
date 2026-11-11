from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto


class KeepTablesTransformer(ITransformer):
    def __init__(self, names: Sequence[str]) -> None:
        self._names = list(names)

    @property
    @override
    def name(self) -> str:
        return "keep_tables"

    @override
    def transform(self, tables: TableSet, context: RunContextDto) -> TableSet:
        return {name: tables[name] for name in self._names}
