from __future__ import annotations

import sys
from dataclasses import replace
from typing import TYPE_CHECKING, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.CommandBase import CommandBase
from reldoc.framework.core.config.AppSettings import AppSettings
from reldoc.framework.etl.pipeline.PipelineStage import PipelineStage
from reldoc.ingestion.pipeline.PipelineFactory import PipelineFactory

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class ETLCommand(CommandBase):
    name = "etl"
    help = "runs the ETL pipeline"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--stage",
            choices=[stage.value for stage in PipelineStage.all()],
            help="runs only this stage; by default, all of them",
        )
        parser.add_argument(
            "--rounds", type=int, default=1, help="repetitions of the load, in rotating order"
        )
        parser.add_argument(
            "--parallel",
            type=int,
            nargs="?",
            const=AppSettings.DEFAULT_PARALLEL_WORKERS,
            metavar="N",
            help=(
                f"turns on parallelism with N workers ({AppSettings.DEFAULT_PARALLEL_WORKERS}"
                " if omitted); without the flag, runs sequentially"
            ),
        )
        parser.add_argument(
            "--reuse-parquet",
            action="store_true",
            help="skip the transform when this code version, seed and inputs made the set on disk",
        )
        parser.add_argument(
            "--concurrent-loads",
            action="store_true",
            help="load both databases at once; for a rebuild, never for a measured load",
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        if args.parallel is not None:
            app = settings.app.model_copy(update={"workers": args.parallel})
            settings = replace(settings, app=app)
        stages = [PipelineStage(args.stage)] if args.stage else list(PipelineStage.all())
        if PipelineStage.LOAD not in stages:
            PipelineFactory(settings).build(
                engine=None, database=None, reuse_parquet=args.reuse_parquet
            ).run(stages)
            return 0
        with Workbench(settings, min_pool_size=settings.app.workers) as workbench:
            pipeline = PipelineFactory(settings).build(
                engine=workbench.mysql.engine,
                database=workbench.mongo.database,
                load_rounds=args.rounds,
                reuse_parquet=args.reuse_parquet,
                concurrent_loads=args.concurrent_loads,
            )
            manifest = pipeline.run(stages)
        if manifest.reused_parquet:
            sys.stdout.write("reused the Parquet set: same code version, seed, level and inputs\n")
        note = "  (at the same time)" if manifest.concurrent_loads else ""
        for load in manifest.loads:
            sys.stdout.write(
                f"round {load.load_round}  {load.target:<6}{load.elapsed_ns / 1e9:>9.2f} s{note}\n"
            )
        return 0
