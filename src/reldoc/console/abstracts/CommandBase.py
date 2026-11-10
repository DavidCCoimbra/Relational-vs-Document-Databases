from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar

from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings
    from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager


class CommandBase(ABC):
    name: ClassVar[str]
    help: ClassVar[str]
    BYTES_PER_MB: ClassVar[int] = 1_000_000
    PASS_MARK: ClassVar[str] = "OK"  # noqa: S105 - a printed mark, not a password
    FAIL_MARK: ClassVar[str] = "FAIL"

    def configure(self, parser: argparse.ArgumentParser) -> None:  # noqa: B027 - optional
        ...

    @abstractmethod
    def run(self, settings: Settings, args: argparse.Namespace) -> int: ...

    @staticmethod
    def _improvements(args: argparse.Namespace) -> StoreImprovementsDto | None:
        return StoreImprovementsDto.all() if args.optimized else None

    @classmethod
    def _mark(cls, passed: bool) -> str:  # noqa: FBT001 - reads as a predicate
        return cls.PASS_MARK if passed else cls.FAIL_MARK

    @classmethod
    def _index_footprint(cls, manager: IIndexManager) -> str:
        megabytes = manager.size_bytes() / cls.BYTES_PER_MB
        return f"{megabytes:8.1f} MB in indexes  {sorted(manager.current())}"
