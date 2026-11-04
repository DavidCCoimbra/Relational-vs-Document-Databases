from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from reldoc.framework.core.config.enums.DataLevel import DataLevel
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.etl.quality.RowCountCheck import RowCountCheck
from reldoc.ingestion.mongo.MongoLoader import MongoLoader
from reldoc.ingestion.mysql.MySQLLoader import MySQLLoader
from reldoc.ingestion.pipeline.PipelineFactory import PipelineFactory

if TYPE_CHECKING:
    from reldoc.framework.etl.pipeline.Pipeline import Pipeline


def build(**targets: object) -> Pipeline:
    engine = MagicMock() if targets.get("mysql") else None
    database = MagicMock() if targets.get("mongo") else None
    return PipelineFactory(Settings.load()).build(engine=engine, database=database)


def test_the_transform_needs_no_database() -> None:
    assert build()._loaders == []


def test_one_loader_per_database_given() -> None:
    loaders = build(mysql=True, mongo=True)._loaders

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
    checks = PipelineFactory.clean_checks(DataLevel.BASE)

    [count] = [c for c in checks if isinstance(c, RowCountCheck)]
    assert count.expected == 100_000


def test_the_full_level_has_no_rating_count_to_check() -> None:
    checks = PipelineFactory.clean_checks(DataLevel.FULL)

    assert not any(isinstance(c, RowCountCheck) for c in checks)
