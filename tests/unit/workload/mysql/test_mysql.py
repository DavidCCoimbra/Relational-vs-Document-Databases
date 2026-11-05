from __future__ import annotations

from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import DBAPIError, IntegrityError

from reldoc.credits.CreditRules import CreditRules
from reldoc.workload.errors.DuplicateRatingError import DuplicateRatingError
from reldoc.workload.errors.InvalidValueError import InvalidValueError
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import MovieId, UserId
from reldoc.workload.model.queries.enums.MovieSort import MovieSort
from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
from reldoc.workload.model.queries.NearbyPairsQuery import NearbyPairsQuery
from reldoc.workload.model.Rating import Rating
from reldoc.workload.mysql.enums.MySQLErrorCode import MySQLErrorCode
from reldoc.workload.mysql.MySQLMovieWriter import MySQLMovieWriter
from reldoc.workload.mysql.MySQLQueries import MySQLQueries
from reldoc.workload.mysql.MySQLRowMapper import MySQLRowMapper
from reldoc.workload.mysql.MySQLStoreProbe import MySQLStoreProbe
from reldoc.workload.mysql.RetryPolicy import RetryPolicy

# --- MySQLQueries -----------------------------------------------------------


def sql(search: MovieSearchQuery, *, stored_average: bool = False) -> tuple[str, dict[str, object]]:
    statement = MySQLQueries.search_movies(search, stored_average=stored_average)
    return str(statement.sql), statement.params


def test_a_search_with_no_filters_has_no_where_and_sorts_by_date() -> None:
    text, params = sql(MovieSearchQuery(limit=5))

    assert "WHERE" not in text
    assert "ORDER BY m.release_date DESC, m.movie_id" in text
    assert params == {"limit": 5}


def test_each_filter_adds_its_condition_and_parameter() -> None:
    text, params = sql(MovieSearchQuery(genre="Drama", year=1995, language="en"))

    assert "JOIN movie_genres" in text
    assert "g.name = :genre" in text
    assert "m.original_language = :language" in text
    assert params["year_start"] == date(1995, 1, 1)
    assert params["year_end"] == date(1995, 12, 31)


def test_by_average_computes_it_unless_it_is_stored() -> None:
    computed, _ = sql(MovieSearchQuery(sort=MovieSort.AVERAGE_RATING))
    stored, _ = sql(MovieSearchQuery(sort=MovieSort.AVERAGE_RATING), stored_average=True)

    assert "CAST(m.rating_sum AS DOUBLE) / m.rating_count" in computed
    assert "FORCE INDEX (imp_movies_average)" not in computed
    assert "FORCE INDEX (imp_movies_average)" in stored
    assert stored.startswith("SELECT STRAIGHT_JOIN")


def test_top_movies_require_a_minimum_of_ratings() -> None:
    statement = MySQLQueries.top_movies_by_genre(
        "Drama", min_ratings=50, limit=10, stored_average=False
    )

    assert "m.rating_count >= :min_ratings" in str(statement.sql)
    assert statement.params == {"genre": "Drama", "min_ratings": 50, "limit": 10}


def test_the_movie_page_uses_the_same_cast_size_and_job_as_the_etl() -> None:
    size = CreditRules.MAIN_CAST_SIZE
    job = CreditRules.DIRECTOR_JOB

    assert f"LIMIT {size}" in str(MySQLQueries.MAIN_CAST)
    assert f"c.job = '{job}'" in str(MySQLQueries.DIRECTORS)
    assert f"LIMIT {size}" in str(MySQLQueries.MOVIE_PAGE)


# --- MySQLRowMapper ---------------------------------------------------------


def test_a_summary_wraps_the_id_and_derives_the_average() -> None:
    row = SimpleNamespace(
        movie_id=862,
        title="Toy Story",
        release_date=date(1995, 10, 30),
        original_language="en",
        rating_count=2,
        rating_sum=9,
    )

    summary = MySQLRowMapper.summary(row)

    assert summary.movie_id == MovieId(862)
    assert summary.average_rating == 4.5


def test_the_movie_page_from_json_is_sorted_like_the_sql() -> None:
    row = SimpleNamespace(
        title="Toy Story",
        overview=None,
        release_date=None,
        poster_path=None,
        rating_count=0,
        rating_sum=0,
        genres='[{"id": 35, "name": "Comedy"}, {"id": 16, "name": "Animation"}]',
        main_cast='[{"id": 2, "name": "B", "character": "x", "order": 1},'
        ' {"id": 1, "name": "A", "character": "y", "order": 0}]',
        directors=None,
    )

    page = MySQLRowMapper.movie_page_from_json(MovieId(862), row)

    assert page.genres == ("Animation", "Comedy")
    assert [c.name for c in page.main_cast] == ["A", "B"]
    assert page.directors == ()
    assert page.average_rating is None


def test_a_rated_movie_gets_its_utc_timezone_back() -> None:
    row = SimpleNamespace(movie_id=862, title="Toy Story", rating=4, rated_at=datetime(2020, 1, 1))  # noqa: DTZ001 - as MySQL returns it

    rated = MySQLRowMapper.rated_movie(row)

    assert rated.rated_at.tzinfo is UTC
    assert rated.rating == 4.0


def test_user_stats_take_the_genre_names_in_order() -> None:
    totals = SimpleNamespace(rating_count=3, rating_sum=12)

    stats = MySQLRowMapper.user_stats(UserId(1), totals, [("Drama",), ("Comedy",)])

    assert stats.favorite_genres == ("Drama", "Comedy")
    assert stats.average_rating == 4.0


# --- MySQLErrorCode and the writer's retries --------------------------------


def error(code: int) -> DBAPIError:
    return DBAPIError("INSERT", {}, SimpleNamespace(errno=code))  # type: ignore[arg-type]


def test_deadlocks_and_lock_waits_are_retryable_duplicates_are_not() -> None:
    assert MySQLErrorCode.retryable() == {MySQLErrorCode.DEADLOCK, MySQLErrorCode.LOCK_WAIT_TIMEOUT}
    assert MySQLMovieWriter._is_conflict(error(MySQLErrorCode.DEADLOCK))
    assert not MySQLMovieWriter._is_conflict(error(MySQLErrorCode.DUPLICATE_KEY))
    assert not MySQLMovieWriter._is_conflict(ValueError())


def test_a_deadlock_is_retried_and_counted() -> None:
    engine = MagicMock()
    connection = engine.begin.return_value.__enter__.return_value
    connection.execute.side_effect = [
        error(MySQLErrorCode.DEADLOCK),
        MagicMock(),
        MagicMock(rowcount=1),
    ]
    conflicts = MagicMock()
    writer = MySQLMovieWriter(engine, conflicts)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("reldoc.workload.mysql.RetryPolicy.time.sleep", lambda _: None)
        writer.delete_user(UserId(1))

    conflicts.add.assert_called_once_with()


# --- RetryPolicy ---------------------------------------------------------------


class ConflictError(Exception):
    pass


def flaky(failures: int) -> tuple[list[int], object]:
    calls: list[int] = []

    def operation() -> None:
        calls.append(1)
        if len(calls) <= failures:
            raise ConflictError

    return calls, operation


def test_a_conflict_is_retried_until_it_succeeds() -> None:
    calls, operation = flaky(2)
    retries: list[int] = []

    RetryPolicy().run(
        operation,  # type: ignore[arg-type]
        is_retryable=lambda e: isinstance(e, ConflictError),
        on_retry=lambda: retries.append(1),
        sleep=lambda _: None,
    )

    assert (len(calls), len(retries)) == (3, 2)


def test_an_error_that_is_not_a_conflict_is_never_retried() -> None:
    calls, operation = flaky(1)

    with pytest.raises(ConflictError):
        RetryPolicy().run(
            operation,  # type: ignore[arg-type]
            is_retryable=lambda _: False,
            on_retry=lambda: None,
            sleep=lambda _: None,
        )
    assert len(calls) == 1


def test_after_the_last_attempt_the_conflict_is_raised() -> None:
    calls, operation = flaky(100)

    with pytest.raises(ConflictError):
        RetryPolicy(max_attempts=3).run(
            operation,  # type: ignore[arg-type]
            is_retryable=lambda _: True,
            on_retry=lambda: None,
            sleep=lambda _: None,
        )
    assert len(calls) == 3


def test_the_delay_grows_exponentially_up_to_a_limit() -> None:
    policy = RetryPolicy(first_delay_s=0.01, max_delay_s=0.05)

    assert [policy.delay_limit(n) for n in range(5)] == [0.01, 0.02, 0.04, 0.05, 0.05]


def test_a_policy_without_attempts_is_rejected() -> None:
    with pytest.raises(InvalidValueError):
        RetryPolicy(max_attempts=0)


def test_the_mismatch_query_compares_each_table_with_its_own_ratings() -> None:
    sql = MySQLStoreProbe._mismatches("users", "user_id")

    assert "FROM users t LEFT JOIN" in sql
    assert "GROUP BY user_id" in sql
    assert "ON r.user_id = t.user_id" in sql


# --- R9 ---------------------------------------------------------------------


def test_r9_lets_the_spatial_index_narrow_then_measures_on_the_sphere() -> None:
    query = NearbyGenresQuery(GeoPoint(-9.14, 38.72), 100.0, min_ratings=5)

    statement = MySQLQueries.nearby_genres(query)
    sql = str(statement.sql)

    assert "ST_Within(u.location, ST_Buffer(" in sql
    assert "ST_Distance_Sphere(u.location" in sql
    assert sql.count("JOIN") == 3
    assert "HAVING COUNT(*) >= :min_ratings" in sql
    assert statement.params["center"] == "POINT(-9.14 38.72)"
    assert statement.params["radius_m"] == 100_000
    assert statement.params["search_m"] > statement.params["radius_m"]


def test_a_new_user_is_written_with_its_location() -> None:
    assert "ST_GeomFromText(:location, 4326, 'axis-order=long-lat')" in str(MySQLQueries.ADD_USER)
    assert MySQLQueries.location(GeoPoint(-9.14, 38.72)) == "POINT(-9.14 38.72)"


# --- Errors of the writes ----------------------------------------------------


def integrity(code: int) -> IntegrityError:
    return IntegrityError("INSERT", {}, SimpleNamespace(errno=code))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (MySQLErrorCode.MISSING_PARENT, NotFoundError),
        (MySQLErrorCode.DUPLICATE_KEY, DuplicateRatingError),
        (3819, InvalidValueError),
    ],
)
def test_a_failed_rating_says_what_went_wrong(code: int, expected: type[Exception]) -> None:
    engine = MagicMock()
    engine.begin.return_value.__enter__.return_value.execute.side_effect = integrity(code)
    command = RateMovieCommand(UserId(1), MovieId(2), Rating(4.0), datetime(2026, 1, 1, tzinfo=UTC))

    with pytest.raises(expected):
        MySQLMovieWriter(engine, MagicMock()).rate_movie(command)


def test_a_search_by_year_passes_dates_even_for_early_years() -> None:
    _, params = sql(MovieSearchQuery(year=7))

    assert params["year_start"] == date(7, 1, 1)


def test_the_average_index_is_forced_only_when_the_genre_is_the_only_filter() -> None:
    by_genre, _ = sql(
        MovieSearchQuery(genre="Drama", sort=MovieSort.AVERAGE_RATING), stored_average=True
    )
    by_year, _ = sql(
        MovieSearchQuery(genre="Drama", year=1995, sort=MovieSort.AVERAGE_RATING),
        stored_average=True,
    )

    assert "FORCE INDEX" in by_genre
    assert "FORCE INDEX" not in by_year
    assert "DESC, m.movie_id" in by_year


def test_r10_joins_seven_tables_from_the_users_near_a_point() -> None:
    query = NearbyPairsQuery(GeoPoint(-9.14, 38.72), 100.0, min_ratings=3, limit=20)

    statement = MySQLQueries.nearby_pairs(query)
    sql = str(statement.sql)

    assert sql.count(" JOIN ") == 7
    assert "ST_Within(u.location, ST_Buffer(" in sql
    assert "ca.cast_order = 0" in sql
    assert f"cc.job = '{CreditRules.DIRECTOR_JOB}'" in sql
    assert statement.params["limit"] == 20
