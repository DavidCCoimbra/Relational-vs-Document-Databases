from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.framework.etl.contracts.TableSet import TableSet


class ILoader(ABC):
    @property
    @abstractmethod
    def target(self) -> Target: ...

    @abstractmethod
    def prepare(self, tables: TableSet) -> None: ...

    @abstractmethod
    def load(self) -> Mapping[str, int]: ...

    @abstractmethod
    def count(self) -> Mapping[str, int]: ...

    @abstractmethod
    def expected_counts(self, tables: TableSet) -> Mapping[str, int]: ...

    @abstractmethod
    def finish(self) -> None:
        """After the load and its counts, untimed: what the database needs to plan well, freed."""
