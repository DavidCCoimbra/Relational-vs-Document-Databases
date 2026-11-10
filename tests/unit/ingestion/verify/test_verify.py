from __future__ import annotations

from typing import TYPE_CHECKING, override
from unittest.mock import MagicMock

from reldoc.ingestion.verify.contracts.IVerifyReader import IVerifyReader
from reldoc.ingestion.verify.DatabaseVerifier import DatabaseVerifier
from reldoc.ingestion.verify.MySQLVerifyReader import MySQLVerifyReader

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.ingestion.verify.contracts.IVerifyReader import (
        CreditFields,
        Locations,
        MovieFields,
        RatingValues,
        Totals,
    )

TOTALS: dict[str, Totals] = {
    IVerifyReader.BY_MOVIE: {862: (2, 9.0)},
    IVerifyReader.BY_USER: {1: (1, 4.0), 2: (1, 5.0)},
    IVerifyReader.STORED_MOVIES: {862: (2, 9.0)},
    IVerifyReader.STORED_USERS: {1: (1, 4.0), 2: (1, 5.0)},
}


class FakeReader(IVerifyReader):
    def __init__(
        self, title: str = "Toy Story", totals: dict[str, Totals] = TOTALS, rating: float = 4.0
    ) -> None:
        self._title = title
        self._totals = totals
        self._rating = rating

    @override
    def counts(self) -> dict[str, int]:
        return {"movies": 1, "ratings": 2}

    @override
    def totals(self) -> dict[str, Totals]:
        return self._totals

    @override
    def movies(self, sample: Sequence[int]) -> dict[int, MovieFields]:
        return {movie: {"title": self._title} for movie in sample}

    @override
    def locations(self) -> Locations:
        return {1: (-9.14, 38.72)}

    @override
    def ratings(self, sample: Sequence[int]) -> RatingValues:
        return {(1, movie): (self._rating, "2020-01-01T00:00:00") for movie in sample}

    @override
    def credits(self, sample: Sequence[int]) -> CreditFields:
        return {"c1": (862, 31, "cast", "Woody", 0, None, None)}


class FakeMongoReader(FakeReader):
    def __init__(self, broken: list[int], **kwargs: object) -> None:
        super().__init__(**kwargs)  # type: ignore[arg-type]
        self._broken = broken

    def broken_embeddings(self, sample: Sequence[int]) -> list[int]:
        return [movie for movie in sample if movie in self._broken]

    def stale_locations(self) -> int:
        return 0


def verifier(mysql: FakeReader, mongo: FakeMongoReader) -> DatabaseVerifier:
    instance = DatabaseVerifier(MagicMock(), MagicMock())
    instance._mysql = mysql  # type: ignore[assignment]
    instance._mongo = mongo  # type: ignore[assignment]
    return instance


def test_equal_values_pass() -> None:
    check = DatabaseVerifier.compare("counts", {"a": 1, "b": 2}, {"a": 1, "b": 2})

    assert check.passed is True
    assert check.detail == "equal values: 2"


def test_different_dicts_show_how_many_differ_and_a_few_of_them() -> None:
    mysql = {i: i for i in range(10)}
    mongo = {i: -i for i in range(10)}

    check = DatabaseVerifier.compare("totals", mysql, mongo)

    assert check.passed is False
    assert check.detail.startswith("differences: 9, e.g.:")
    assert check.detail.count("(") == DatabaseVerifier.DIFFERENCES_SHOWN


def test_different_scalars_show_both_values() -> None:
    check = DatabaseVerifier.compare("count", 3, 4)

    assert check.detail == "MySQL=3 MongoDB=4"


def test_two_databases_with_the_same_data_pass_every_check() -> None:
    report = verifier(FakeReader(), FakeMongoReader([])).verify(seed=42)

    assert report.passed is True
    assert report.checks[0].name == "counts"
    assert report.checks[-1].detail == "1 of 1 movies"


def test_a_movie_that_differs_fails_the_field_by_field_check() -> None:
    report = verifier(FakeReader(), FakeMongoReader([], title="Toy Story 2")).verify(seed=42)

    [fields] = [c for c in report.checks if "field by field" in c.name]
    assert fields.passed is False
    assert report.passed is False


def test_a_broken_embedding_fails_its_check() -> None:
    report = verifier(FakeReader(), FakeMongoReader([862])).verify(seed=42)

    assert report.checks[-1].passed is False
    assert report.checks[-1].detail == "0 of 1 movies"


def test_stored_totals_that_drift_from_the_ratings_are_caught() -> None:
    drifted = {**TOTALS, IVerifyReader.STORED_MOVIES: {862: (3, 9.0)}}

    report = verifier(FakeReader(totals=drifted), FakeMongoReader([])).verify(seed=42)

    [check] = [c for c in report.checks if c.name == "movie totals in MySQL vs ratings"]
    assert check.passed is False


def test_the_report_record_says_whether_it_passed() -> None:
    report = verifier(FakeReader(), FakeMongoReader([])).verify(seed=42)

    record = report.record()

    assert record["passed"] is True
    assert record["seed"] == 42


def test_a_person_in_two_roles_is_listed_once_as_in_mongodb() -> None:
    connection = MagicMock()
    connection.execute.return_value = [(31,), (12,), (31,)]

    assert MySQLVerifyReader._ids(connection, "SELECT person_id FROM cast_credits", 862) == [12, 31]


def test_a_rating_with_another_value_fails_the_rating_check() -> None:
    report = verifier(FakeReader(), FakeMongoReader([], rating=3.5)).verify(seed=42)

    [check] = [c for c in report.checks if c.name.startswith("ratings of the")]
    assert check.passed is False
    assert report.passed is False
