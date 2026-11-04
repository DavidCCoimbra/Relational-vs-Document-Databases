from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.benchmark.reporting.ManifestFile import ManifestFile
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.ingestion.sample.SampleChecker import SampleChecker
from reldoc.framework.core.config.enums.DataLevel import DataLevel

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class SampleCheckCommand(CommandBase):
    name = "sample-check"
    help = "draws a level's sample with several seeds and compares each with the population"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 11)))
        parser.add_argument("--level", default=None, help="by default, the level in RELDOC_LEVEL")

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        level = DataLevel(args.level) if args.level else settings.app.level
        seeds = sorted({settings.app.sample_seed, *args.seeds})
        rows = SampleChecker(settings).check_seeds(level, seeds)
        manifest = ManifestFile(settings.app.manifests_dir, f"sample-check-{level}")
        manifest.save(
            {
                "kind": "sample-check",
                "level": level.value,
                "code_version": settings.app.code_version,
                "official_seed": settings.app.sample_seed,
                "rows": SampleChecker.as_records(rows),
            }
        )
        sys.stdout.write(
            f"{'seed':>10} {'ratings':>9} {'users':>7} {'movies':>7} {'med/user':>9} "
            f"{'mean':>7} {'ranked':>7} {'spearman':>9}\n"
        )
        for row in rows:
            seed = "population" if row.seed is None else str(row.seed)
            spearman = "" if row.rank_correlation is None else f"{row.rank_correlation:.3f}"
            sys.stdout.write(
                f"{seed:>10} {row.ratings:>9} {row.users:>7} {row.movies:>7} "
                f"{row.median_ratings_per_user:>9.0f} {row.mean_rating:>7.3f} "
                f"{row.ranked_movies:>7} {spearman:>9}\n"
            )
        sys.stdout.write(f"report at {manifest.path}\n")
        return 0
