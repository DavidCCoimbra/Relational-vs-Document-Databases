from __future__ import annotations

from datetime import UTC, date, datetime

from reldoc.benchmark.answers.AnswersMarkdown import AnswersMarkdown
from reldoc.benchmark.answers.dtos.AnswerDto import AnswerDto
from reldoc.benchmark.answers.PlainValue import PlainValue
from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import MovieId, PersonId, UserId
from reldoc.workload.model.results.NearbyGenreDto import NearbyGenreDto

INPUTS = PlanInputsDto(UserId(1), MovieId(2), PersonId(3), GeoPoint(-9.14, 38.72))


def test_results_become_plain_values_with_dates_as_text() -> None:
    plain = PlainValue.of((NearbyGenreDto("Drama", 3, 3.5, 2), date(1995, 1, 1)))

    assert plain == [
        {"genre": "Drama", "rating_count": 3, "average_rating": 3.5, "users": 2},
        "1995-01-01",
    ]
    assert PlainValue.of(datetime(2020, 1, 1, tzinfo=UTC)) == "2020-01-01T00:00:00+00:00"


def test_averages_that_differ_only_in_the_last_digits_are_the_same() -> None:
    mysql = PlainValue.of(3.3333333333333335)
    mongo = PlainValue.of(3.333333333333333)

    assert AnswerDto("R2", mysql, mongo).same is True
    assert AnswerDto("R2", PlainValue.of(3.5), PlainValue.of(3.25)).same is False


def test_a_different_answer_shows_both_databases() -> None:
    answers = [
        AnswerDto("R1", [{"title": "Toy Story"}], [{"title": "Toy Story"}]),
        AnswerDto("R6", {"title": "Heat"}, {"title": "Heat 2"}),
    ]

    markdown = AnswersMarkdown.of(INPUTS, answers)

    assert "1 of 2 queries give the same answer" in markdown
    assert "## R1: same in both" in markdown
    assert "| title     |" in markdown
    assert "## R6: DIFFERENT" in markdown
    assert "### MySQL" in markdown
    assert '"Heat 2"' in markdown
