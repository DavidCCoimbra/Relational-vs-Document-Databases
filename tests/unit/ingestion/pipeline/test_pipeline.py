from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from reldoc.framework.core.config.enums.DataLevel import DataLevel
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.etl.quality.RowCountCheck import RowCountCheck
from reldoc.framework.infrastructure.connections.dtos.DatabasesDto import DatabasesDto
from reldoc.ingestion.mongo.MongoLoader import MongoLoader
from reldoc.ingestion.mysql.MySQLLoader import MySQLLoader
from reldoc.ingestion.pipeline.PipelineIngestionBuilder import PipelineIngestionBuilder
from reldoc.ingestion.pipeline.QualityRules import QualityRules

if TYPE_CHECKING:
    from reldoc.framework.etl.pipeline.Pipeline import Pipeline


def build(*, with_databases: bool = False) -> Pipeline:
    databases = DatabasesDto(MagicMock(), MagicMock()) if with_databases else None
    return PipelineIngestionBuilder(Settings.load()).build(databases=databases)


def test_the_transform_needs_no_database() -> None:
    assert build()._loaders == []


def test_one_loader_per_database_when_the_databases_are_given() -> None:
    loaders = build(with_databases=True)._loaders

    assert [type(loader) for loader in loaders] == [MySQLLoader, MongoLoader]


def test_ratings_are_sampled_before_the_catalog_and_credits_are_built() -> None:
    names = [t.name for t in build()._transformers]

    assert names == [
        "clean_movies",
        "sample_ratings",
        "locate_users",
        "build_movies",
        "build_credits",
        "embed_credits_subset",
        "keep_tables",
    ]


def test_each_database_gets_its_own_batch_size() -> None:
    context = build()._context

    assert set(context.batch_sizes) == set(Target.all())


def test_a_level_with_a_target_checks_the_number_of_ratings() -> None:
    checks = QualityRules.clean_checks(DataLevel.BASE)

    [count] = [c for c in checks if isinstance(c, RowCountCheck)]
    assert count.expected == 100_000
