from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from typing import TYPE_CHECKING, ClassVar, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.framework.core.config.AppSettings import AppSettings
from reldoc.framework.etl.pipeline.enums.PipelineStage import PipelineStage
from reldoc.ingestion.pipeline.PipelineFactory import PipelineFactory

if TYPE_CHECKING:
    from reldoc.framework.core.config.Settings import Settings
    from reldoc.framework.etl.manifest.dtos.RunManifestDto import RunManifestDto


class ETLCommand(CommandBase):
    name = "etl"
    help = "runs the ETL pipeline"
    NS_PER_S: ClassVar[int] = 1_000_000_000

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
        settings = self._with_workers(settings, args.parallel)
        stages = self._stages(args)
        if PipelineStage.LOAD not in stages:
            PipelineFactory(settings).build(engine=None, database=None).run(stages)
            return 0
        with Workbench(settings, min_pool_size=settings.app.workers) as workbench:
            pipeline = PipelineFactory(settings).build(
                engine=workbench.mysql.engine,
                database=workbench.mongo.database,
                load_rounds=args.rounds,
            )
            manifest = pipeline.run(stages)
        self._print_loads(manifest)
        return 0

    @staticmethod
    def _with_workers(settings: Settings, parallel: int | None) -> Settings:
        if parallel is None:
            return settings
        app = AppSettings.model_validate({**settings.app.model_dump(), "workers": parallel})
        return replace(settings, app=app)

    @staticmethod
    def _stages(args: argparse.Namespace) -> list[PipelineStage]:
        return [PipelineStage(args.stage)] if args.stage else list(PipelineStage.all())

    @classmethod
    def _print_loads(cls, manifest: RunManifestDto) -> None:
        for load in manifest.loads:
            sys.stdout.write(
                f"round {load.load_round}  {load.target:<6}{load.elapsed_ns / cls.NS_PER_S:>9.2f} s\n"
            )
