from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class CommandBase(ABC):
    name: ClassVar[str]
    help: ClassVar[str]

    def configure(self, parser: argparse.ArgumentParser) -> None:  # noqa: B027 - optional
        ...

    @abstractmethod
    def run(self, settings: Settings, args: argparse.Namespace) -> int: ...
