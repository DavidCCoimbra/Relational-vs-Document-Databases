from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, override

from reldoc.benchmark.figures.ResultsFigures import ResultsFigures
from reldoc.benchmark.summary.ReportShelf import ReportShelf
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.framework.core.files.RecordName import RecordName

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class FiguresCommand(CommandBase):
    name = "figures"
    help = "draws the report's figures from the latest results, as PDF and PNG"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--session", help="the session to read; by default the newest one")
        parser.add_argument(
            "--out", type=Path, help="the folder; by default data/results/<time>_figures"
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        app = settings.app
        directory: Path = args.out or app.results_dir / RecordName.of("figures")
        saved = ResultsFigures(
            ReportShelf(app.manifests_dir, args.session or app.session or None), directory
        ).draw()
        for path in saved:
            sys.stdout.write(f"{path}\n")
        if not saved:
            sys.stdout.write("no reports yet: run a level first (make level-1)\n")
        return 0
