from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from reldoc.ingestion.mongo.MongoLoadPlan import MongoLoadPlan
from reldoc.ingestion.mysql.MySQLSchema import MySQLSchema
from reldoc.tuning.indexes.enums.IndexGroupId import IndexGroupId
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog
from reldoc.tuning.indexes.MongoIndexManager import MongoIndexManager
from reldoc.tuning.indexes.MySQLIndexManager import MySQLIndexManager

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


def test_r9_has_a_spatial_index_in_each_database_and_keeps_it() -> None:
    [group] = IndexCatalog.selected([IndexGroupId.NEARBY_RATINGS])

    assert [index.kind for index in group.mysql] == ["SPATIAL INDEX"]
    assert [index.keys for index in group.mongo] == [(("location", "2dsphere"),)]
    assert IndexGroupId.NEARBY_RATINGS in IndexCatalog.KEPT


def test_the_movie_page_group_is_only_for_mysql() -> None:
    [group] = IndexCatalog.selected([IndexGroupId.MOVIE_PAGE])

    assert [index.table for index in group.mysql] == ["cast_credits", "crew_credits"]
    assert group.mongo == ()


def test_no_catalog_index_can_take_over_a_foreign_keys_own_index() -> None:
    """MySQL drops the index it made for a foreign key when another index starts with the same
    column, and then that other index can never be dropped. So such a column needs its own."""
    for group in IndexCatalog.GROUPS:
        for index in group.mysql:
            table = MySQLSchema.table(index.table)
            first = index.columns.split(",")[0].split()[0]
            in_foreign_key = any(fk.parent.name == first for fk in table.foreign_keys)
            own_index = any(
                [column.name for column in schema_index.columns] == [first]
                for schema_index in table.indexes
            )
            primary = [column.name for column in table.primary_key.columns][:1] == [first]
            assert not in_foreign_key or own_index or primary, f"{index.name}: {table.name}.{first}"
