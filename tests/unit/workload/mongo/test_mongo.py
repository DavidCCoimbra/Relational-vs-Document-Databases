from __future__ import annotations

from datetime import UTC, date, datetime
from unittest.mock import MagicMock

import pytest
from bson import MaxKey, MinKey
from pymongo.errors import BulkWriteError

from reldoc.credits.etl.EmbedCreditsSubsetTransformer import EmbedCreditsSubsetTransformer
from reldoc.credits.mongo.CreditType import CreditType
from reldoc.framework.core.errors.DuplicateRecordError import DuplicateRecordError
from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
from reldoc.workload.improvements.StoreImprovements import StoreImprovements
from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
from reldoc.workload.model.commands.CastCreditDto import CastCreditDto
from reldoc.workload.model.commands.GenreDto import GenreDto
from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
from reldoc.workload.model.Ids import GenreId, MovieId, PersonId, UserId
from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
from reldoc.workload.model.Rating import Rating
from reldoc.workload.mongo.MongoDocumentFactory import MongoDocumentFactory
from reldoc.workload.mongo.MongoDocumentMapper import MongoDocumentMapper
from reldoc.workload.mongo.MongoMovieWriter import MongoMovieWriter
from reldoc.workload.mongo.MongoPipelines import MongoPipelines


def movie(cast_size: int) -> AddMovieCommand:
    return AddMovieCommand(
        MovieId(1),
        "New",
        "en",
        date(2026, 1, 2),
        (GenreDto(GenreId(18), "Drama"),),
        tuple(CastCreditDto(f"c{i}", PersonId(i), f"role {i}", i) for i in range(cast_size)),
    )


# --- MongoPipelines ---------------------------------------------------------


def test_a_users_ratings_are_a_range_over_the_composite_id() -> None:
    match = MongoPipelines.user_ratings(UserId(7))["_id"]

    assert match["$gte"] == {"user_id": 7, "movie_id": MinKey()}
    assert match["$lte"] == {"user_id": 7, "movie_id": MaxKey()}


def test_a_year_filter_covers_the_whole_year_in_utc() -> None:
    match = MongoPipelines.movie_search(MovieSearchQuery(year=1995, genre="Drama"))

    assert match["genres.name"] == "Drama"
    assert match["release_date"] == {
        "$gte": datetime(1995, 1, 1, tzinfo=UTC),
        "$lt": datetime(1996, 1, 1, tzinfo=UTC),
    }


def test_without_a_stored_average_the_totals_just_increment() -> None:
    change = MongoPipelines.movie_totals_change(1, 4.0, stored_average=False)

    assert change == {"$inc": {"rating_count": 1, "rating_sum": 4.0}}


def test_with_a_stored_average_the_update_recomputes_it() -> None:
    change = MongoPipelines.movie_totals_change(1, 4.0, stored_average=True)

    assert isinstance(change, list)
    assert change[-1] == {"$set": {"average_rating": MongoPipelines.COMPUTED_AVERAGE}}


# --- MongoDocumentFactory ---------------------------------------------------


def test_a_rating_is_keyed_by_the_user_and_movie_pair() -> None:
    command = RateMovieCommand(
        UserId(1), MovieId(862), Rating(4.5), datetime(2026, 1, 1, tzinfo=UTC)
    )

    document = MongoDocumentFactory.rating(command)

    assert document == {
        "_id": {"user_id": 1, "movie_id": 862},
        "rating": 4.5,
        "rated_at": datetime(2026, 1, 1, tzinfo=UTC),
    }


def test_a_new_movie_embeds_only_the_main_cast_with_names() -> None:
    size = EmbedCreditsSubsetTransformer.MAIN_CAST_SIZE
    command = movie(size + 3)
    names = {PersonId(i): f"person {i}" for i in range(size + 3)}

    document = MongoDocumentFactory.movie(command, names, stored_average=False)

    assert len(document["main_cast"]) == size
    assert document["main_cast"][0]["name"] == "person 0"
    assert "average_rating" not in document
    assert document["release_date"] == datetime(2026, 1, 2, tzinfo=UTC)


def test_with_a_stored_average_a_new_movie_starts_with_none() -> None:
    document = MongoDocumentFactory.movie(movie(0), {}, stored_average=True)

    assert document["average_rating"] is None


def test_every_cast_credit_becomes_a_credit_document() -> None:
    documents = MongoDocumentFactory.cast_credits(movie(2))

    assert [d["_id"] for d in documents] == ["c0", "c1"]
    assert {d["type"] for d in documents} == {CreditType.CAST.value}


# --- MongoDocumentMapper ----------------------------------------------------


def test_a_movie_page_sorts_the_genres_by_id() -> None:
    document = {
        "_id": 862,
        "title": "Toy Story",
        "rating_count": 2,
        "rating_sum": 9.0,
        "release_date": datetime(1995, 10, 30, tzinfo=UTC),
        "genres": [{"id": 35, "name": "Comedy"}, {"id": 16, "name": "Animation"}],
        "main_cast": [{"person_id": 31, "name": "Tom Hanks", "character": "Woody", "order": 0}],
        "directors": [{"person_id": 7879, "name": "John Lasseter"}],
    }

    page = MongoDocumentMapper.movie_page(MovieId(862), document)

    assert page.genres == ("Animation", "Comedy")
    assert page.release_date == date(1995, 10, 30)
    assert page.average_rating == 4.5
    assert page.directors[0].name == "John Lasseter"


def test_a_summary_without_a_release_date_has_none() -> None:
    summary = MongoDocumentMapper.summary(
        {"_id": 1, "title": "x", "rating_count": 0, "rating_sum": 0.0}
    )

    assert summary.release_date is None
    assert summary.average_rating is None


# --- MongoMovieWriter -------------------------------------------------------


def writer_failing_with(error: Exception) -> MongoMovieWriter:
    client = MagicMock()
    client.start_session.return_value.__enter__.return_value.with_transaction.side_effect = error
    return MongoMovieWriter(client, MagicMock(), ConflictCounter(), StoreImprovements())


def test_a_duplicate_credit_in_the_bulk_insert_is_a_duplicate_record() -> None:
    writer = writer_failing_with(BulkWriteError({"writeErrors": [{"code": 11000}]}))

    with pytest.raises(DuplicateRecordError):
        writer.add_movie(movie(2))


def test_any_other_bulk_error_is_left_as_it_is() -> None:
    writer = writer_failing_with(BulkWriteError({"writeErrors": [{"code": 121}]}))

    with pytest.raises(BulkWriteError):
        writer.add_movie(movie(2))
