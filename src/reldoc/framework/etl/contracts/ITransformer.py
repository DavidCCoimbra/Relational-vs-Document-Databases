from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto


class ITransformer(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def transform(self, tables: TableSet, context: RunContextDto) -> TableSet: ...
