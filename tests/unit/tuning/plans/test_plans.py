from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pandas as pd
from pymongo.monitoring import CommandStartedEvent

from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
from reldoc.tuning.plans.MongoCommandListener import MongoCommandListener
from reldoc.tuning.plans.MongoExplainSummary import MongoExplainSummary
from reldoc.tuning.plans.PlanInputsFinder import PlanInputsFinder
from reldoc.tuning.plans.PlannedOperations import PlannedOperations
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import MovieId, PersonId, UserId
from reldoc.workload.model.queries.enums.MovieSort import MovieSort

if TYPE_CHECKING:
    import pytest

INPUTS = PlanInputsDto(UserId(1), MovieId(862), PersonId(31), GeoPoint(-9.14, 38.72))


def test_the_nine_reads_are_planned() -> None:
    assert list(PlannedOperations.of(MagicMock(), INPUTS)) == [f"R{n}" for n in range(1, 10)]


def test_r9_looks_around_the_busiest_users_location() -> None:
    store = MagicMock()

    PlannedOperations.of(store, INPUTS)["R9"]()

    [query] = store.nearby_genres.call_args.args
    assert query.center == INPUTS.center
    assert query.radius_km == PlannedOperations.NEARBY_KM


def test_each_read_gets_its_fixed_arguments() -> None:
    store = MagicMock()
    operations = PlannedOperations.of(store, INPUTS)

    for operation in operations.values():
        operation()

    r2 = store.search_movies.call_args_list[1].args[0]
    assert (r2.genre, r2.sort) == (PlannedOperations.GENRE, MovieSort.AVERAGE_RATING)
    store.movie_page.assert_called_once_with(MovieId(862))
    store.filmography.assert_called_once_with(PersonId(31))
    store.user_stats.assert_called_once_with(UserId(1), top_genres=PlannedOperations.TOP_GENRES)


def test_the_inputs_are_the_busiest_user_movie_and_person(
    monkeypatch: pytest.MonkeyPatch, tmp_path: pytest.TempPathFactory
) -> None:
    monkeypatch.setenv("RELDOC_DATA_DIR", str(tmp_path))
    settings = Settings.load()
    ParquetStore(settings.app.clean_dir).write(
        {
            "users": pd.DataFrame(
                {
                    "user_id": [1, 2, 3],
                    "rating_count": [5, 9, 9],
                    "longitude": [0.0, -9.14, 1.0],
                    "latitude": [0.0, 38.72, 1.0],
                }
            ),
            "movies": pd.DataFrame({"movie_id": [862, 8844], "rating_count": [3, 1]}),
            "cast_credits": pd.DataFrame({"person_id": [31, 31, 7, 7, 2]}),
        }
    )

    inputs = PlanInputsFinder.busiest(settings)

    assert inputs == PlanInputsDto(UserId(2), MovieId(862), PersonId(7), GeoPoint(-9.14, 38.72))


def started(name: str, command: dict[str, object]) -> CommandStartedEvent:
    event = MagicMock(spec=CommandStartedEvent)
    event.command_name = name
    event.command = command
    return event


def test_the_listener_keeps_only_reads_while_active_and_drops_request_fields() -> None:
    listener = MongoCommandListener()
    listener.started(started("find", {"find": "movies"}))
    listener.active = True
    listener.started(started("insert", {"insert": "ratings"}))
    listener.started(started("aggregate", {"aggregate": "ratings", "lsid": 1, "$db": "movies"}))

    assert listener.commands == [{"aggregate": "ratings"}]


def test_a_find_explain_is_summarised() -> None:
    explain = {
        "queryPlanner": {
            "winningPlan": {
                "stage": "LIMIT",
                "inputStage": {"stage": "IXSCAN", "indexName": "reldoc_movies_genre_release"},
            }
        },
        "executionStats": {"nReturned": 20, "totalDocsExamined": 20, "totalKeysExamined": 20},
    }

    summary = MongoExplainSummary.of(explain)

    assert summary["plan"] == ["LIMIT", "IXSCAN[reldoc_movies_genre_release]"]
    assert summary["returned"] == 20
    assert summary["pipeline"] == []


def test_an_aggregate_explain_reads_the_cursor_stage_and_lists_the_pipeline() -> None:
    explain = {
        "stages": [
            {
                "$cursor": {
                    "queryPlanner": {"winningPlan": {"stage": "COLLSCAN"}},
                    "executionStats": {"nReturned": 7},
                }
            },
            {"$group": {}},
            {"$sort": {}},
        ]
    }

    summary = MongoExplainSummary.of(explain)

    assert summary["plan"] == ["COLLSCAN"]
    assert summary["pipeline"] == ["$group", "$sort"]
