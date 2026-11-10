"""Runs with the data loaded (`make rebuild`): W1 to W4 commit whole, or roll back leaving no trace.

Every write here is undone, or uses IDs above any in the data.
"""

from __future__ import annotations

from contextlib import suppress
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import text

from reldoc.bootstrap.Workbench import Workbench
from reldoc.framework.core.config.Settings import Settings
from reldoc.workload.errors.DuplicateRatingError import DuplicateRatingError
from reldoc.workload.errors.DuplicateRecordError import DuplicateRecordError
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
from reldoc.workload.model.commands.dtos.CastCreditDto import CastCreditDto
from reldoc.workload.model.commands.dtos.GenreDto import GenreDto
from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import GenreId, MovieId, PersonId, UserId
from reldoc.workload.model.Rating import Rating

if TYPE_CHECKING:
    from collections.abc import Iterator

    from reldoc.workload.contracts.IProbedStore import IProbedStore

pytestmark = pytest.mark.integration

TARGETS = ("mysql", "mongo")
UNUSED_MOVIE_ID = MovieId(9_000_001)
UNUSED_USER_ID = UserId(9_000_002)
MISSING_PERSON_ID = PersonId(-1)
LISBON = GeoPoint(-9.14, 38.72)
RATED_AT = datetime(2026, 11, 1, 12, 0, 0, 987_654, tzinfo=UTC)


@pytest.fixture(scope="module")
def workbench() -> Iterator[Workbench]:
    with Workbench(Settings.load()) as bench:
        yield bench


@pytest.fixture(scope="module")
def stores(workbench: Workbench) -> dict[str, IProbedStore]:
    return {"mysql": workbench.mysql.store(), "mongo": workbench.mongo.store()}


@pytest.fixture(params=TARGETS)
def store(request: pytest.FixtureRequest, stores: dict[str, IProbedStore]) -> IProbedStore:
    return stores[request.param]


@pytest.fixture(scope="module")
def movie(workbench: Workbench) -> MovieId:
    with workbench.mysql.engine.connect() as connection:
        found = connection.execute(
            text("SELECT movie_id FROM movies WHERE rating_count > 0 ORDER BY movie_id LIMIT 1")
        ).scalar_one()
    return MovieId(found)


@pytest.fixture(scope="module")
def person(workbench: Workbench) -> PersonId:
    with workbench.mysql.engine.connect() as connection:
        found = connection.execute(
            text("SELECT person_id FROM cast_credits ORDER BY person_id LIMIT 1")
        ).scalar_one()
    return PersonId(found)


@pytest.fixture(scope="module")
def genre(workbench: Workbench) -> GenreDto:
    with workbench.mysql.engine.connect() as connection:
        found = connection.execute(
            text("SELECT genre_id, name FROM genres ORDER BY genre_id LIMIT 1")
        ).one()
    return GenreDto(GenreId(found.genre_id), found.name)


@pytest.fixture
def new_user(store: IProbedStore) -> Iterator[UserId]:
    store.add_user(UNUSED_USER_ID, LISBON)
    yield UNUSED_USER_ID
    with suppress(NotFoundError):
        store.delete_user(UNUSED_USER_ID)


def rating(user: UserId, movie: MovieId, score: float = 4.0) -> RateMovieCommand:
    return RateMovieCommand(user, movie, Rating(score), RATED_AT)


def new_movie(genre: GenreDto, cast: tuple[CastCreditDto, ...] = ()) -> AddMovieCommand:
    return AddMovieCommand(UNUSED_MOVIE_ID, "New Movie", "en", date(2026, 11, 1), (genre,), cast)


# --- Successful transactions ------------------------------------------------


def test_rating_a_movie_updates_both_totals_and_can_be_undone(
    store: IProbedStore, new_user: UserId, movie: MovieId
) -> None:
    before = store.movie_page(movie).rating_count

    store.rate_movie(rating(new_user, movie, 4.5))
    assert store.movie_page(movie).rating_count == before + 1
    assert store.user_stats(new_user, top_genres=1).average_rating == 4.5

    store.update_rating(new_user, movie, Rating(2.0))
    assert store.user_stats(new_user, top_genres=1).average_rating == 2.0

    store.delete_rating(new_user, movie)
    assert store.movie_page(movie).rating_count == before
    assert store.user_stats(new_user, top_genres=1).rating_count == 0


def test_deleting_a_user_removes_its_ratings_and_fixes_the_movie_totals(
    store: IProbedStore, new_user: UserId, movie: MovieId
) -> None:
    before = store.movie_page(movie).rating_count
    store.rate_movie(rating(new_user, movie))

    store.delete_user(new_user)

    assert store.movie_page(movie).rating_count == before
    assert store.user_history(new_user, limit=1) == []
    with pytest.raises(NotFoundError):
        store.user_stats(new_user, top_genres=1)


def test_an_added_movie_reads_the_same_in_both(
    stores: dict[str, IProbedStore], genre: GenreDto, person: PersonId
) -> None:
    command = new_movie(genre, (CastCreditDto("test-credit-00000000001", person, "Someone", 0),))
    try:
        for each in stores.values():
            each.add_movie(command)

        assert stores["mysql"].movie_page(UNUSED_MOVIE_ID) == stores["mongo"].movie_page(
            UNUSED_MOVIE_ID
        )
    finally:
        for each in stores.values():
            each.delete_movie(UNUSED_MOVIE_ID)


def test_a_new_rating_keeps_the_same_time_in_both(
    stores: dict[str, IProbedStore], movie: MovieId
) -> None:
    histories = {}
    for target, each in stores.items():
        each.add_user(UNUSED_USER_ID, LISBON)
        try:
            each.rate_movie(rating(UNUSED_USER_ID, movie))
            histories[target] = each.user_history(UNUSED_USER_ID, limit=1)
        finally:
            each.delete_user(UNUSED_USER_ID)

    assert histories["mysql"] == histories["mongo"]
    assert histories["mysql"][0].rated_at == RATED_AT.replace(microsecond=0)


# --- Rollback: a write that fails leaves no trace ---------------------------


def test_a_rating_by_a_missing_user_leaves_the_movie_totals_untouched(
    store: IProbedStore, movie: MovieId
) -> None:
    page = store.movie_page(movie)

    with pytest.raises(NotFoundError):
        store.rate_movie(rating(UNUSED_USER_ID, movie))

    assert store.movie_page(movie) == page
    assert store.total_mismatches() == 0


def test_a_rating_of_a_missing_movie_leaves_the_user_untouched(
    store: IProbedStore, new_user: UserId
) -> None:
    with pytest.raises(NotFoundError):
        store.rate_movie(rating(new_user, UNUSED_MOVIE_ID))

    assert store.user_stats(new_user, top_genres=1).rating_count == 0
    assert store.user_history(new_user, limit=1) == []


def test_a_duplicate_rating_rolls_everything_back(
    store: IProbedStore, new_user: UserId, movie: MovieId
) -> None:
    store.rate_movie(rating(new_user, movie))
    page = store.movie_page(movie)
    user = store.user_stats(new_user, top_genres=1)

    with pytest.raises(DuplicateRatingError):
        store.rate_movie(rating(new_user, movie))

    assert store.movie_page(movie) == page
    assert store.user_stats(new_user, top_genres=1) == user


def test_a_movie_with_a_missing_person_is_not_created(store: IProbedStore, genre: GenreDto) -> None:
    cast = (CastCreditDto("rollback-credit-0000001", MISSING_PERSON_ID, "Nobody", 0),)

    with pytest.raises(NotFoundError):
        store.add_movie(new_movie(genre, cast))

    with pytest.raises(NotFoundError):
        store.movie_page(UNUSED_MOVIE_ID)


# --- The same errors, and the totals check ----------------------------------


def test_a_duplicate_user_is_the_same_error_in_both(store: IProbedStore, new_user: UserId) -> None:
    with pytest.raises(DuplicateRecordError):
        store.add_user(new_user, LISBON)


def test_a_duplicate_movie_is_the_same_error_in_both(store: IProbedStore, genre: GenreDto) -> None:
    store.add_movie(new_movie(genre))
    try:
        with pytest.raises(DuplicateRecordError):
            store.add_movie(new_movie(genre))
    finally:
        store.delete_movie(UNUSED_MOVIE_ID)


def test_the_stored_totals_match_the_ratings(store: IProbedStore) -> None:
    assert store.total_mismatches() == 0


def test_the_totals_check_finds_a_broken_total(store: IProbedStore, movie: MovieId) -> None:
    count = store.movie_rating_count(movie)
    store.set_rating_count_unsafely(movie, count + 1)
    try:
        assert store.total_mismatches() == 1
    finally:
        store.set_rating_count_unsafely(movie, count)
