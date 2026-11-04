from __future__ import annotations

import pandas as pd
import pytest

from reldoc.framework.core.errors.QualityGateError import QualityGateError
from reldoc.framework.etl.quality.NotEmptyCheck import NotEmptyCheck
from reldoc.framework.etl.quality.NotNullCheck import NotNullCheck
from reldoc.framework.etl.quality.QualityGate import QualityGate
from reldoc.framework.etl.quality.ReferentialIntegrityCheck import ReferentialIntegrityCheck
from reldoc.framework.etl.quality.RowCountCheck import RowCountCheck
from reldoc.framework.etl.quality.SchemaCheck import SchemaCheck
from reldoc.framework.etl.quality.Severity import Severity
from reldoc.framework.etl.quality.UniqueKeyCheck import UniqueKeyCheck

MOVIES = pd.DataFrame({"movie_id": [1, 2, 3], "title": ["A", "B", None]})
RATINGS = pd.DataFrame({"user_id": [10, 10, 11], "movie_id": [1, 2, 9]})
TABLES = {"movies": MOVIES, "ratings": RATINGS}


# --- QualityCheckBase (base) ------------------------------------------------


def test_a_missing_table_fails_the_check() -> None:
    result = NotEmptyCheck("people").check(TABLES)

    assert result.passed is False
    assert result.detail == "table missing"


def test_a_missing_column_fails_the_check_instead_of_raising() -> None:
    result = NotNullCheck("movies", ["year"]).check(TABLES)

    assert result.passed is False
    assert "column missing" in result.detail


def test_the_result_keeps_the_severity_of_the_check() -> None:
    result = NotEmptyCheck("people", severity=Severity.WARNING).check(TABLES)

    assert result.severity is Severity.WARNING


# --- the checks -------------------------------------------------------------


def test_schema_passes_with_the_exact_columns_and_types() -> None:
    dtypes = {str(column): str(dtype) for column, dtype in MOVIES.dtypes.items()}

    assert SchemaCheck("movies", dtypes).check(TABLES).passed is True


def test_schema_reports_a_wrong_type_and_an_extra_column() -> None:
    result = SchemaCheck("movies", {"movie_id": "string"}).check(TABLES)

    assert result.passed is False
    assert "movie_id" in result.detail
    assert "title" in result.detail


def test_not_empty() -> None:
    assert NotEmptyCheck("movies").check(TABLES).passed is True
    assert NotEmptyCheck("movies").check({"movies": MOVIES.iloc[0:0]}).passed is False


def test_row_count() -> None:
    assert RowCountCheck("movies", 3).check(TABLES).passed is True
    assert RowCountCheck("movies", 4).check(TABLES).passed is False


def test_unique_key_counts_the_duplicates() -> None:
    assert UniqueKeyCheck("movies", ["movie_id"]).check(TABLES).passed is True

    result = UniqueKeyCheck("ratings", ["user_id"]).check(TABLES)
    assert result.passed is False
    assert result.detail == "duplicates: 1"


def test_not_null_reports_the_offending_columns() -> None:
    assert NotNullCheck("movies", ["movie_id"]).check(TABLES).passed is True

    result = NotNullCheck("movies", ["movie_id", "title"]).check(TABLES)
    assert result.passed is False
    assert result.detail == "nulls: {'title': 1}"


def test_referential_integrity_counts_the_orphans() -> None:
    result = ReferentialIntegrityCheck("ratings", "movie_id", "movies", "movie_id").check(TABLES)

    assert result.passed is False
    assert result.detail == "orphans: 1"


def test_referential_integrity_ignores_null_keys() -> None:
    ratings = pd.DataFrame({"movie_id": [1, None]})
    tables = {"movies": MOVIES, "ratings": ratings}

    assert (
        ReferentialIntegrityCheck("ratings", "movie_id", "movies", "movie_id").check(tables).passed
    )


def test_referential_integrity_fails_without_the_parent_table() -> None:
    result = ReferentialIntegrityCheck("ratings", "movie_id", "people", "id").check(TABLES)

    assert result.passed is False
    assert result.detail == "parent table missing"


def test_every_check_has_a_name_that_says_what_it_checks() -> None:
    assert UniqueKeyCheck("movies", ["movie_id"]).name == "unique(movies[movie_id])"
    assert (
        ReferentialIntegrityCheck("ratings", "movie_id", "movies", "movie_id").name
        == "fk(ratings.movie_id -> movies.movie_id)"
    )


# --- QualityGate and GateReport ---------------------------------------------


def test_a_gate_reports_every_check() -> None:
    gate = QualityGate("raw", [NotEmptyCheck("movies"), RowCountCheck("movies", 3)])

    report = gate.evaluate(TABLES)

    assert report.gate == "raw"
    assert len(report.results) == 2
    assert report.passed is True


def test_only_errors_fail_a_gate_warnings_are_only_recorded() -> None:
    gate = QualityGate(
        "clean",
        [NotNullCheck("movies", ["title"], severity=Severity.WARNING), NotEmptyCheck("movies")],
    )

    report = gate.enforce(TABLES)

    assert report.passed is True
    assert [r.check for r in report.warnings] == ["not_null(movies[title])"]
    assert report.failures == []


def test_enforce_raises_with_every_failure_in_the_message() -> None:
    gate = QualityGate("clean", [RowCountCheck("movies", 9), NotEmptyCheck("people")])

    with pytest.raises(QualityGateError, match="gate 'clean' failed") as error:
        gate.enforce(TABLES)

    assert "row_count(movies=9)" in str(error.value)
    assert "not_empty(people)" in str(error.value)
