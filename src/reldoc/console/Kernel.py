from __future__ import annotations

import argparse
from typing import TYPE_CHECKING, ClassVar

from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.core.logs.LoggingSetup import LoggingSetup
from reldoc.framework.core.Project import Project

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.console.abstracts.CommandBase import CommandBase


class Kernel:
    PROGRAM: ClassVar[str] = Project.NAME
    DESCRIPTION: ClassVar[str] = " vs ".join(t.label for t in Target.all()) + ": movies"

    def __init__(self, commands: Sequence[CommandBase]) -> None:
        self._commands = commands

    def build_parser(self) -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(prog=self.PROGRAM, description=self.DESCRIPTION)
        parser.add_argument("--version", action="version", version=f"%(prog)s {Project.VERSION}")
        subparsers = parser.add_subparsers(dest="command", required=True, metavar="<command>")
        for command in self._commands:
            subparser = subparsers.add_parser(command.name, help=command.help)
            command.configure(subparser)
            subparser.set_defaults(handler=command)
        return parser

    def run(self, argv: Sequence[str] | None = None) -> int:
        self._install_tracebacks()
        args = self.build_parser().parse_args(argv)
        settings = Settings.load()
        LoggingSetup.configure(settings.app.log_level)
        handler: CommandBase = args.handler
        return handler.run(settings, args)

    @staticmethod
    def _install_tracebacks() -> None:
        try:
            from rich.traceback import install  # noqa: PLC0415 - optional, a dev package
        except ImportError:
            return
        install(show_locals=True)
