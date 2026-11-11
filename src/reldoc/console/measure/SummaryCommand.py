from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, override

from reldoc.benchmark.summary.ReportShelf import ReportShelf
from reldoc.benchmark.summary.ResultsSummary import ResultsSummary
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.framework.core.files.RecordName import RecordName

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class SummaryCommand(CommandBase):
    name = "summary"
    help = "prints the latest results as tables and saves them as Markdown"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--session", help="the session to read; by default the newest one")
        parser.add_argument(
            "--out", type=Path, help="the Markdown file; by default in data/results"
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        app = settings.app
        markdown = ResultsSummary(
            ReportShelf(app.manifests_root, args.session or app.session or None)
        ).markdown()
        path: Path = args.out or app.results_dir / f"{RecordName.of('summary')}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(markdown, encoding="utf-8")
        sys.stdout.write(f"{markdown}\nsaved at {path}\n")
        return 0
