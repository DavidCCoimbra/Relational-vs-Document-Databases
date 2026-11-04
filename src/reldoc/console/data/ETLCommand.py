from __future__ import annotations

import argparse
import contextlib
import sys
from dataclasses import replace
from typing import TYPE_CHECKING, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.metrics.PrometheusLoadObserver import PrometheusLoadObserver
from reldoc.framework.core.config.AppSettings import AppSettings
from reldoc.framework.etl.pipeline.enums.PipelineStage import PipelineStage
from reldoc.ingestion.pipeline.PipelineFactory import PipelineFactory

if TYPE_CHECKING:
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
            "--rounds",
            type=self.at_least_one,
            default=1,
            help="repetitions of the load, in rotating order",
        )
        parser.add_argument(
            "--parallel",
            type=self.at_least_one,
            nargs="?",
            const=AppSettings.DEFAULT_PARALLEL_WORKERS,
            metavar="N",
            help=(
                f"turns on parallelism with N workers ({AppSettings.DEFAULT_PARALLEL_WORKERS}"
                " if omitted); without the flag, runs sequentially"
            ),
        )

    @staticmethod
    def at_least_one(text: str) -> int:
        value = int(text)
        if value < 1:
            msg = f"must be at least 1, got {value}"
            raise argparse.ArgumentTypeError(msg)
        return value

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        if args.parallel is not None:
            app = AppSettings.model_validate(
                {**settings.app.model_dump(), "workers": args.parallel}
            )
            settings = replace(settings, app=app)
        stages = [PipelineStage(args.stage)] if args.stage else list(PipelineStage.all())
        if PipelineStage.LOAD not in stages:
            PipelineFactory(settings).build(engine=None, database=None).run(stages)
            return 0
        observer = (
            PrometheusLoadObserver.pushing(settings.app.pushgateway)
            if settings.app.monitoring
            else None
        )
        with (
            Workbench(settings, min_pool_size=settings.app.workers) as workbench,
            observer or contextlib.nullcontext(),
        ):
            pipeline = PipelineFactory(settings).build(
                engine=workbench.mysql.engine,
                database=workbench.mongo.database,
                load_rounds=args.rounds,
                observer=observer,
            )
            manifest = pipeline.run(stages)
        for load in manifest.loads:
            sys.stdout.write(
                f"round {load.load_round}  {load.target:<6}{load.elapsed_ns / 1e9:>9.2f} s\n"
            )
        return 0
