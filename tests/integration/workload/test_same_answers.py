"""Runs with the data loaded (`make rebuild`): both databases give the same answer to R5 and R9."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlalchemy import text

from reldoc.bootstrap.Workbench import Workbench
from reldoc.framework.core.config.Settings import Settings
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import UserId
from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
from reldoc.workload.model.queries.NearbyPairsQuery import NearbyPairsQuery

if TYPE_CHECKING:
    from collections.abc import Iterator

    from reldoc.workload.model.results.NearbyPairDto import NearbyPairDto

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def workbench() -> Iterator[Workbench]:
    with Workbench(Settings.load()) as bench:
        yield bench


def test_r5_names_the_same_favourite_genres(workbench: Workbench) -> None:
    with workbench.mysql.engine.connect() as connection:
        users = connection.execute(
            text("SELECT user_id FROM users WHERE rating_count > 0 ORDER BY user_id LIMIT 20")
        ).scalars()
        ids = [UserId(user) for user in users]
    mysql, mongo = workbench.mysql.store(), workbench.mongo.store()

    for user in ids:
        assert mysql.user_stats(user, top_genres=5) == mongo.user_stats(user, top_genres=5)


@pytest.mark.parametrize(
    "center", [GeoPoint(-73.932496, 40.879057), GeoPoint(-9.14, 38.72), GeoPoint(139.69, 35.69)]
)
def test_r9_counts_the_same_genres_ratings_and_users(
    workbench: Workbench, center: GeoPoint
) -> None:
    query = NearbyGenresQuery(center, 100.0, min_ratings=5)

    mysql = workbench.mysql.store().nearby_genres(query)
    mongo = workbench.mongo.store().nearby_genres(query)

    assert [(g.genre, g.rating_count, g.users) for g in mysql] == [
        (g.genre, g.rating_count, g.users) for g in mongo
    ]
    assert [g.average_rating for g in mysql] == pytest.approx([g.average_rating for g in mongo])


@pytest.mark.parametrize(
    "center", [GeoPoint(-73.932496, 40.879057), GeoPoint(-9.14, 38.72), GeoPoint(139.69, 35.69)]
)
def test_r10_finds_the_same_pairs_in_the_same_order(workbench: Workbench, center: GeoPoint) -> None:
    query = NearbyPairsQuery(center, 100.0, min_ratings=3, limit=20)

    mysql = workbench.mysql.store().nearby_pairs(query)
    mongo = workbench.mongo.store().nearby_pairs(query)

    def key(p: NearbyPairDto) -> tuple[int, int, str, int, int]:
        return (p.director_id, p.actor_id, p.genre, p.rating_count, p.users)

    assert [key(p) for p in mysql] == [key(p) for p in mongo]
    assert [p.average_rating for p in mysql] == pytest.approx([p.average_rating for p in mongo])
