from __future__ import annotations

from dataclasses import replace
from unittest.mock import MagicMock

import pytest

from reldoc.bootstrap.Bootstrap import Bootstrap
from reldoc.bootstrap.MongoEngineKit import MongoEngineKit
from reldoc.bootstrap.MySQLEngineKit import MySQLEngineKit
from reldoc.bootstrap.Workbench import Workbench
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.Settings import Settings
from reldoc.ingestion.mysql.enums.BulkLoad import BulkLoad
from reldoc.workload.mongo.MongoMovieStore import MongoMovieStore
from reldoc.workload.mysql.MySQLMovieStore import MySQLMovieStore


def test_there_is_one_kit_per_target_in_target_order() -> None:
    workbench = Workbench(Settings.load())
    assert [kit.target for kit in workbench.kits] == list(Target.all())
    assert isinstance(workbench.kit(Target.MYSQL), MySQLEngineKit)
    assert isinstance(workbench.kit(Target.MONGO), MongoEngineKit)


def test_an_unknown_target_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown target"):
        Workbench(Settings.load()).kit("oracle")  # type: ignore[arg-type]


def test_mongodb_refuses_a_bulk_load_variant() -> None:
    kit = Workbench(Settings.load()).kit(Target.MONGO)

    with pytest.raises(ValueError, match="no bulk-load variant"):
        kit.loader(batch_size=10, workers=1, bulk=BulkLoad.CHECKS_OFF)


def test_the_pool_is_never_smaller_than_asked() -> None:
    settings = Settings.load()
    small = replace(settings, app=settings.app.model_copy(update={"pool_size": 4}))
    assert Workbench(small, min_pool_size=16).mysql._pool_size == 16
    assert Workbench(small).mongo._pool_size == 4


def test_closing_the_workbench_closes_every_store_it_made() -> None:
    workbench = Workbench(Settings.load())
    stores = [MagicMock(), MagicMock()]
    for kit, store in zip(workbench.kits, stores, strict=True):
        kit._stores.append(store)
    with workbench:
        pass
    for store in stores:
        store.close.assert_called_once()


@pytest.mark.parametrize(
    ("target", "store_type"), [(Target.MYSQL, MySQLMovieStore), (Target.MONGO, MongoMovieStore)]
)
def test_a_single_store_is_built_for_its_target(target: Target, store_type: type) -> None:
    store = Bootstrap.create_store(target, Settings.load())
    try:
        assert isinstance(store, store_type)
    finally:
        store.close()
