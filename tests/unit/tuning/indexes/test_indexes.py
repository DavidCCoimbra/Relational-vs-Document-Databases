from __future__ import annotations

from typing import TYPE_CHECKING, override
from unittest.mock import MagicMock

import pytest

from reldoc.ingestion.mongo.MongoLoadPlan import MongoLoadPlan
from reldoc.ingestion.mysql.MySQLSchema import MySQLSchema
from reldoc.tuning.indexes.IIndexManager import IIndexManager
from reldoc.tuning.indexes.IndexBuildTimer import IndexBuildTimer
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog
from reldoc.tuning.indexes.IndexGroupId import IndexGroupId
from reldoc.tuning.indexes.MongoIndexManager import MongoIndexManager
from reldoc.tuning.indexes.MySQLIndexManager import MySQLIndexManager

if TYPE_CHECKING:
    from collections.abc import Collection

# --- IndexCatalog -----------------------------------------------------------


def test_there_is_one_group_per_id() -> None:
    assert [group.number for group in IndexCatalog.GROUPS] == list(IndexGroupId)


def test_every_index_carries_the_prefix_so_the_schema_is_never_touched() -> None:
    for group in IndexCatalog.GROUPS:
        names = [index.name for index in group.mysql] + [index.name for index in group.mongo]
        assert all(name.startswith(IndexCatalog.PREFIX) for name in names)
    assert IndexCatalog.PREFIX == "reldoc_"


def test_every_index_points_to_a_real_table_or_collection() -> None:
    tables = {table.name for table in MySQLSchema.tables()}
    for group in IndexCatalog.GROUPS:
        assert {index.table for index in group.mysql} <= tables
        assert {index.collection for index in group.mongo} <= set(MongoLoadPlan.SCHEMAS)


def test_mysql_matches_the_prefix_literally_not_as_a_wildcard() -> None:
    assert MySQLIndexManager.like_prefix() == IndexCatalog.PREFIX.replace("_", "\\_") + "%"
    assert "\\_" in MySQLIndexManager.like_prefix()


def test_selected_keeps_the_catalog_order() -> None:
    chosen = IndexCatalog.selected([3, 1])

    assert [group.number for group in chosen] == [1, 3]


def test_an_unknown_group_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown index groups: \\[9\\]"):
        IndexCatalog.selected([1, 9])


def test_the_kept_groups_exist() -> None:
    assert set(IndexCatalog.KEPT) <= {group.number for group in IndexCatalog.GROUPS}


# --- IndexBuildTimer --------------------------------------------------------


class FakeManager(IIndexManager):
    def __init__(self, seconds: list[float]) -> None:
        self._seconds = iter(seconds)
        self.calls: list[tuple[int, ...]] = []

    @override
    def set_groups(self, numbers: Collection[int]) -> float:
        self.calls.append(tuple(numbers))
        return next(self._seconds) if numbers else 0.0

    @override
    def current(self) -> set[str]:
        return set()

    @override
    def refresh_statistics(self) -> None: ...

    @override
    def size_bytes(self) -> int:
        return 0

    @override
    def data_bytes(self) -> int:
        return 0


def test_each_group_is_built_from_nothing_and_the_median_kept() -> None:
    manager = FakeManager([3.0, 1.0, 2.0])

    times = IndexBuildTimer.median_times(manager, [2], repeats=3)

    assert times == {"2": 2.0}
    assert manager.calls == [(), (2,), (), (2,), (), (2,), ()]


# --- the managers -----------------------------------------------------------


def test_mysql_drops_what_is_not_wanted_and_adds_what_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = MagicMock()
    manager = MySQLIndexManager(engine)
    monkeypatch.setattr(
        manager,
        "_existing",
        lambda: {"reldoc_ratings_year": "ratings", "reldoc_movies_release": "movies"},
    )

    manager.set_groups([IndexGroupId.GENRE_AND_YEAR, IndexGroupId.USER_HISTORY])

    connection = engine.begin.return_value.__enter__.return_value
    statements = [str(c.args[0]) for c in connection.execute.call_args_list]
    assert statements == [
        "ALTER TABLE ratings DROP INDEX reldoc_ratings_year",
        "ALTER TABLE ratings ADD INDEX reldoc_ratings_history (user_id, rated_at DESC, movie_id)",
    ]


def test_mongo_only_sees_the_indexes_with_the_prefix() -> None:
    database = MagicMock()
    database.list_collection_names.return_value = ["movies"]
    database.__getitem__.return_value.list_indexes.return_value = [
        {"name": "_id_"},
        {"name": "reldoc_movies_genre_release"},
    ]

    assert MongoIndexManager(database).current() == {"reldoc_movies_genre_release"}


def test_mongo_creates_each_wanted_index_with_its_keys() -> None:
    database = MagicMock()
    database.list_collection_names.return_value = []

    MongoIndexManager(database).set_groups([IndexGroupId.USER_HISTORY])

    collection = database.__getitem__.return_value
    collection.create_index.assert_called_once_with(
        [("_id.user_id", 1), ("rated_at", -1), ("_id.movie_id", 1)], name="reldoc_ratings_history"
    )
