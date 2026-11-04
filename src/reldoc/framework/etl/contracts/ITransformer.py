from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.RunContext import RunContext
    from reldoc.framework.etl.contracts.TableSet import TableSet


class ITransformer(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def transform(self, tables: TableSet, context: RunContext) -> TableSet: ...
