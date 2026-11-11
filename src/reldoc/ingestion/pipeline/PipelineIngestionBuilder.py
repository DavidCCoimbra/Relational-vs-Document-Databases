from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.catalog.etl.BuildMoviesTransformer import BuildMoviesTransformer
from reldoc.catalog.etl.CleanMoviesTransformer import CleanMoviesTransformer
from reldoc.catalog.etl.TmdbExtractor import TmdbExtractor
from reldoc.credits.etl.BuildCreditsTransformer import BuildCreditsTransformer
from reldoc.credits.etl.CreditsExtractor import CreditsExtractor
from reldoc.credits.etl.EmbedCreditsSubsetTransformer import EmbedCreditsSubsetTransformer
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.etl.dtos.RunContextDto import RunContextDto
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
from reldoc.framework.etl.pipeline.Pipeline import Pipeline
from reldoc.framework.etl.quality.QualityGate import QualityGate
from reldoc.framework.etl.steps.KeepTablesTransformer import KeepTablesTransformer
from reldoc.ingestion.mongo.MongoLoader import MongoLoader
from reldoc.ingestion.mysql.MySQLLoader import MySQLLoader
from reldoc.ingestion.pipeline.QualityRules import QualityRules
from reldoc.ratings.etl.CitiesExtractor import CitiesExtractor
from reldoc.ratings.etl.LocateUsersTransformer import LocateUsersTransformer
from reldoc.ratings.etl.MovieLensExtractor import MovieLensExtractor
from reldoc.ratings.etl.SampleRatingsTransformer import SampleRatingsTransformer

if TYPE_CHECKING:
    from reldoc.framework.core.config.Settings import Settings
    from reldoc.framework.etl.contracts.ILoader import ILoader
    from reldoc.framework.infrastructure.connections.dtos.DatabasesDto import DatabasesDto


class PipelineIngestionBuilder:
    def __init__(self, settings: Settings) -> None:
        self._app = settings.app

    def build(
        self,
        *,
        databases: DatabasesDto | None,
        load_rounds: int = 1,
    ) -> Pipeline:
        app = self._app
        return Pipeline(
            extractors=[
                TmdbExtractor(app.raw_dir),
                CreditsExtractor(app.raw_dir),
                MovieLensExtractor(app.raw_dir),
                CitiesExtractor(app.raw_dir),
            ],
            transformers=[
                CleanMoviesTransformer(),
                SampleRatingsTransformer(),
                LocateUsersTransformer(),
                BuildMoviesTransformer(),
                BuildCreditsTransformer(),
                EmbedCreditsSubsetTransformer(),
                KeepTablesTransformer(QualityRules.CLEAN_TABLES),
            ],
            raw_gate=QualityGate("raw", QualityRules.raw_checks()),
            clean_gate=QualityGate("clean", QualityRules.clean_checks(app.level)),
            store=ParquetStore(app.clean_dir),
            loaders=self._loaders(databases),
            manifests_dir=app.manifests_dir,
            context=RunContextDto(
                seed=app.sample_seed,
                level=app.level,
                code_version=app.code_version,
                workers=app.workers,
                session=app.session,
                batch_sizes={target: self._batch_size(target) for target in Target.all()},
            ),
            load_rounds=load_rounds,
        )

    def _loaders(self, databases: DatabasesDto | None) -> list[ILoader]:
        if databases is None:
            return []

        workers = self._app.workers
        mysql_batch = self._batch_size(Target.MYSQL)
        mongo_batch = self._batch_size(Target.MONGO)

        return [
            MySQLLoader(databases.mysql, batch_size=mysql_batch, workers=workers),
            MongoLoader(databases.mongo, batch_size=mongo_batch, workers=workers),
        ]

    def _batch_size(self, target: Target) -> int:
        return self._app.batch_size(target, self._app.workers)
