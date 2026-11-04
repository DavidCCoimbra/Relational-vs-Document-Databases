from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from reldoc.framework.etl.contracts.TableSet import TableSet


class IExtractor(ABC):
    @property
    @abstractmethod
    def source(self) -> str: ...

    @property
    @abstractmethod
    def inputs(self) -> Sequence[Path]: ...

    @abstractmethod
    def extract(self) -> TableSet: ...
