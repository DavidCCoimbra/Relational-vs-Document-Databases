from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from reldoc.catalog.etl.BuildMoviesTransformer import BuildMoviesTransformer
from reldoc.catalog.etl.CleanMoviesTransformer import CleanMoviesTransformer
from reldoc.catalog.etl.TmdbExtractor import TmdbExtractor
from reldoc.credits.etl.BuildCreditsTransformer import BuildCreditsTransformer
from reldoc.credits.etl.CreditsExtractor import CreditsExtractor
from reldoc.credits.etl.EmbedCreditsSubsetTransformer import EmbedCreditsSubsetTransformer
from reldoc.framework.core.config.Target import Target
from reldoc.framework.etl.contracts.RunContext import RunContext
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
from reldoc.framework.etl.pipeline.Pipeline import Pipeline
from reldoc.framework.etl.quality.NotEmptyCheck import NotEmptyCheck
from reldoc.framework.etl.quality.NotNullCheck import NotNullCheck
from reldoc.framework.etl.quality.QualityGate import QualityGate
from reldoc.framework.etl.quality.ReferentialIntegrityCheck import ReferentialIntegrityCheck
from reldoc.framework.etl.quality.RowCountCheck import RowCountCheck
from reldoc.framework.etl.quality.UniqueKeyCheck import UniqueKeyCheck
from reldoc.framework.etl.steps.KeepTablesTransformer import KeepTablesTransformer
from reldoc.ingestion.mongo.MongoLoader import MongoLoader
from reldoc.ingestion.mysql.MySQLLoader import MySQLLoader
from reldoc.ratings.etl.MovieLensExtractor import MovieLensExtractor
from reldoc.ratings.etl.SampleRatingsTransformer import SampleRatingsTransformer

if TYPE_CHECKING:
    from pymongo.database import Database
    from sqlalchemy.engine import Engine

    from reldoc.framework.core.config.DataLevel import DataLevel
    from reldoc.framework.core.config.Settings import Settings
    from reldoc.framework.etl.contracts.ILoader import ILoader
    from reldoc.framework.etl.quality.QualityCheckBase import QualityCheckBase
    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class PipelineFactory:
    RAW_TABLES: ClassVar[tuple[str, ...]] = (
        "raw_movies",
        "raw_keywords",
        "raw_credits",
        "raw_ratings",
        "raw_links",
    )
    CLEAN_TABLES: ClassVar[tuple[str, ...]] = (
        "movies",
        "users",
        "ratings",
        "people",
        "cast_credits",
        "crew_credits",
    )

    def __init__(self, settings: Settings) -> None:
        self._app = settings.app

    def build(
        self,
        *,
        engine: Engine | None,
        database: Database[MongoDocument] | None,
        load_rounds: int = 1,
        reuse_parquet: bool = False,
        concurrent_loads: bool = False,
    ) -> Pipeline:
        """No engine or database means no load into it: the transform stage needs neither.
        `reuse_parquet` and `concurrent_loads` are for rebuilds between measurements, never for a
        measured load."""
        app = self._app
        return Pipeline(
            extractors=[
                TmdbExtractor(app.raw_dir),
                CreditsExtractor(app.raw_dir),
                MovieLensExtractor(app.raw_dir),
            ],
            transformers=[
                CleanMoviesTransformer(),
                SampleRatingsTransformer(),
                BuildMoviesTransformer(),
                BuildCreditsTransformer(),
                EmbedCreditsSubsetTransformer(),
                KeepTablesTransformer(self.CLEAN_TABLES),
            ],
            raw_gate=QualityGate("raw", [NotEmptyCheck(table) for table in self.RAW_TABLES]),
            clean_gate=QualityGate("clean", self.clean_checks(app.level)),
            store=ParquetStore(app.clean_dir),
            loaders=self._loaders(engine, database),
            manifests_dir=app.manifests_dir,
            context=RunContext(
                seed=app.sample_seed,
                level=app.level,
                code_version=app.code_version,
                workers=app.workers,
                batch_sizes={target: self._batch_size(target) for target in Target.all()},
            ),
            load_rounds=load_rounds,
            reuse_parquet=reuse_parquet,
            concurrent_loads=concurrent_loads,
        )

    @staticmethod
    def clean_checks(level: DataLevel) -> list[QualityCheckBase]:
        checks: list[QualityCheckBase] = [
            UniqueKeyCheck("movies", ["movie_id"]),
            UniqueKeyCheck("users", ["user_id"]),
            UniqueKeyCheck("ratings", ["user_id", "movie_id"]),
            UniqueKeyCheck("people", ["person_id"]),
            UniqueKeyCheck("cast_credits", ["credit_id"]),
            UniqueKeyCheck("crew_credits", ["credit_id"]),
            NotNullCheck("movies", ["movie_id", "title", "original_title", "rating_count"]),
            NotNullCheck("ratings", ["user_id", "movie_id", "rating", "rated_at"]),
            NotNullCheck("people", ["person_id", "name"]),
            ReferentialIntegrityCheck("ratings", "user_id", "users", "user_id"),
            ReferentialIntegrityCheck("ratings", "movie_id", "movies", "movie_id"),
            ReferentialIntegrityCheck("cast_credits", "movie_id", "movies", "movie_id"),
            ReferentialIntegrityCheck("cast_credits", "person_id", "people", "person_id"),
            ReferentialIntegrityCheck("crew_credits", "movie_id", "movies", "movie_id"),
            ReferentialIntegrityCheck("crew_credits", "person_id", "people", "person_id"),
        ]

        if level.rating_target is not None:
            checks.append(RowCountCheck("ratings", level.rating_target))

        return checks

    def _loaders(
        self, engine: Engine | None, database: Database[MongoDocument] | None
    ) -> list[ILoader]:
        workers = self._app.workers
        loaders: list[ILoader] = []

        if engine is not None:
            batch = self._batch_size(Target.MYSQL)
            loaders.append(MySQLLoader(engine, batch_size=batch, workers=workers))

        if database is not None:
            batch = self._batch_size(Target.MONGO)
            loaders.append(MongoLoader(database, batch_size=batch, workers=workers))

        return loaders

    def _batch_size(self, target: Target) -> int:
        return self._app.batch_size(target, self._app.workers)
