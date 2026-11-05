from __future__ import annotations

from datetime import UTC, date, datetime
from unittest.mock import MagicMock

import pytest
from bson import MaxKey, MinKey
from pymongo.errors import BulkWriteError, WriteError

from reldoc.credits.CreditRules import CreditRules
from reldoc.credits.enums.CreditType import CreditType
from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
from reldoc.workload.errors.DuplicateRecordError import DuplicateRecordError
from reldoc.workload.errors.InvalidValueError import InvalidValueError
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
from reldoc.workload.model.commands.dtos.CastCreditDto import CastCreditDto
from reldoc.workload.model.commands.dtos.GenreDto import GenreDto
from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import GenreId, MovieId, PersonId, UserId
from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
from reldoc.workload.model.queries.NearbyPairsQuery import NearbyPairsQuery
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

    location = {"type": "Point", "coordinates": [-9.14, 38.72]}

    document = MongoDocumentFactory.rating(command, location)

    assert document == {
        "_id": {"user_id": 1, "movie_id": 862},
        "rating": 4.5,
        "rated_at": datetime(2026, 1, 1, tzinfo=UTC),
        "location": location,
    }


def test_a_new_user_carries_its_location_as_geojson() -> None:
    document = MongoDocumentFactory.user(UserId(7), GeoPoint(-9.14, 38.72))

    assert document["location"] == {"type": "Point", "coordinates": [-9.14, 38.72]}
    assert (document["rating_count"], document["rating_sum"]) == (0, 0.0)


def test_a_new_movie_embeds_only_the_main_cast_with_names() -> None:
    size = CreditRules.MAIN_CAST_SIZE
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
    return MongoMovieWriter(client, MagicMock(), ConflictCounter(), StoreImprovementsDto())


def test_a_duplicate_credit_in_the_bulk_insert_is_a_duplicate_record() -> None:
    writer = writer_failing_with(BulkWriteError({"writeErrors": [{"code": 11000}]}))

    with pytest.raises(DuplicateRecordError):
        writer.add_movie(movie(2))


def test_any_other_bulk_error_is_left_as_it_is() -> None:
    writer = writer_failing_with(BulkWriteError({"writeErrors": [{"code": 121}]}))

    with pytest.raises(BulkWriteError):
        writer.add_movie(movie(2))


# --- R9 and the copy of the location ----------------------------------------


def test_r9_starts_from_the_ratings_near_the_point_with_one_lookup() -> None:
    query = NearbyGenresQuery(GeoPoint(-9.14, 38.72), 100.0, min_ratings=5)

    pipeline = MongoPipelines.nearby_genres(query)

    within = pipeline[0]["$match"]["location"]["$geoWithin"]["$centerSphere"]
    assert within == [[-9.14, 38.72], query.radius_radians]
    lookup = next(stage["$lookup"] for stage in pipeline if "$lookup" in stage)
    assert lookup["from"] == "movies"
    assert sum("$lookup" in stage for stage in pipeline) == 1
    assert {"$match": {"total": {"$gte": 5}}} in pipeline


def test_rating_a_movie_copies_the_users_location_into_the_rating() -> None:
    client, database = MagicMock(), MagicMock()
    session = client.start_session.return_value.__enter__.return_value
    session.with_transaction.side_effect = lambda operation, **_: operation(session)
    location = {"type": "Point", "coordinates": [-9.14, 38.72]}
    collections: dict[str, MagicMock] = {}
    database.__getitem__.side_effect = lambda name: collections.setdefault(name, MagicMock())
    writer = MongoMovieWriter(client, database, ConflictCounter(), StoreImprovementsDto())
    collections["users"].find_one.return_value = {"_id": 1, "location": location}

    writer.rate_movie(
        RateMovieCommand(UserId(1), MovieId(862), Rating(4.5), datetime(2026, 1, 1, tzinfo=UTC))
    )

    [inserted] = collections["ratings"].insert_one.call_args.args
    assert inserted["location"] == location


def test_a_document_the_validator_refuses_is_an_invalid_value() -> None:
    refused = WriteError("Document failed validation", code=MongoMovieWriter.VALIDATION_FAILED)

    with pytest.raises(InvalidValueError):
        writer_failing_with(refused).add_movie(movie(2))


def test_ratings_per_year_sort_by_date_first_so_the_index_can_cover_them() -> None:
    pipeline = MongoPipelines.ratings_per_year()

    assert pipeline[0] == {"$sort": {"rated_at": 1}}
    assert "$group" in pipeline[2]


def test_r10_needs_one_join_because_the_rest_is_inside_the_movie() -> None:
    query = NearbyPairsQuery(GeoPoint(-9.14, 38.72), 100.0, min_ratings=3, limit=20)

    pipeline = MongoPipelines.nearby_pairs(query)
    stages = [next(iter(stage)) for stage in pipeline]

    assert stages.count("$lookup") == 1
    assert stages[0] == "$match"
    assert {"$match": {"movie.main_cast.order": 0}} in pipeline
    assert pipeline[-1] == {"$limit": 20}
