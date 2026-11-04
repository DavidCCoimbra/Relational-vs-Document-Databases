from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from reldoc.workload.errors.InvalidValueError import InvalidValueError
from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import MovieId, UserId
from reldoc.workload.model.queries.enums.MovieSort import MovieSort
from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
from reldoc.workload.model.Rating import Rating
from reldoc.workload.model.RatingAverage import RatingAverage


@pytest.mark.parametrize("value", [0.5, 1.0, 3.5, 5.0])
def test_ratings_in_half_steps_between_half_and_five_are_valid(value: float) -> None:
    assert Rating(value).value == value


@pytest.mark.parametrize("value", [0.0, 0.25, 5.5, 3.3, -1.0])
def test_any_other_rating_is_rejected_when_created(value: float) -> None:
    with pytest.raises(InvalidValueError, match="invalid rating"):
        Rating(value)


def test_the_average_comes_from_the_stored_totals() -> None:
    assert RatingAverage.of(9.0, 2) == 4.5


def test_a_movie_with_no_ratings_has_no_average() -> None:
    assert RatingAverage.of(0.0, 0) is None


def test_a_rating_is_stored_in_utc_with_whole_seconds() -> None:
    lisbon_summer = timezone(timedelta(hours=1))
    command = RateMovieCommand(
        UserId(1), MovieId(862), Rating(4.0), datetime(2026, 7, 1, 12, 0, 0, 999_999, lisbon_summer)
    )

    assert command.stored_at == datetime(2026, 7, 1, 11, 0, 0, tzinfo=UTC)


def test_a_search_by_default_sorts_by_release_date_and_returns_twenty() -> None:
    search = MovieSearchQuery()

    assert (search.sort, search.limit) == (MovieSort.RELEASE_DATE, 20)
    assert (search.genre, search.year, search.language) == (None, None, None)


@pytest.mark.parametrize("limit", [0, -5])
def test_a_search_needs_a_positive_limit(limit: int) -> None:
    with pytest.raises(InvalidValueError, match="limit"):
        MovieSearchQuery(limit=limit)


@pytest.mark.parametrize("year", [0, 9999])
def test_a_search_year_out_of_range_is_rejected(year: int) -> None:
    with pytest.raises(InvalidValueError, match="year"):
        MovieSearchQuery(year=year)


# --- GeoPoint and NearbyGenresQuery ------------------------------------------


def test_a_location_outside_the_globe_is_rejected() -> None:
    with pytest.raises(InvalidValueError):
        GeoPoint(-181.0, 0.0)
    with pytest.raises(InvalidValueError):
        GeoPoint(0.0, 90.5)


def test_the_nearby_radius_is_given_in_metres_and_radians_on_the_same_sphere() -> None:
    query = NearbyGenresQuery(GeoPoint(-9.14, 38.72), 100.0)

    assert query.radius_m == 100_000
    assert query.radius_radians == pytest.approx(100.0 / NearbyGenresQuery.EARTH_RADIUS_KM)


@pytest.mark.parametrize(("radius", "minimum"), [(0.0, 1), (100.0, 0)])
def test_a_nearby_query_needs_a_radius_and_at_least_one_rating(radius: float, minimum: int) -> None:
    with pytest.raises(InvalidValueError):
        NearbyGenresQuery(GeoPoint(0.0, 0.0), radius, min_ratings=minimum)
