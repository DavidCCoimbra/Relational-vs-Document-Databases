from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import MovieId, PersonId, UserId

if TYPE_CHECKING:
    import pandas as pd

    from reldoc.framework.core.config.Settings import Settings


class PlanInputsFinder:
    """The most active user, movie and person: a plan should show a real cost, not an empty
    result."""

    @classmethod
    def busiest(cls, settings: Settings) -> PlanInputsDto:
        tables = ParquetStore(settings.app.clean_dir).read(["movies", "users", "cast_credits"])
        people = tables["cast_credits"]["person_id"].value_counts()
        most_credits = people[people == people.max()].index.min()
        users = tables["users"]
        user = cls._most_rated(users, "user_id")
        home = users.loc[users["user_id"] == user].iloc[0]
        return PlanInputsDto(
            UserId(user),
            MovieId(cls._most_rated(tables["movies"], "movie_id")),
            PersonId(int(most_credits)),
            GeoPoint(float(home["longitude"]), float(home["latitude"])),
        )

    @staticmethod
    def _most_rated(table: pd.DataFrame, key: str) -> int:
        ordered = table.sort_values(["rating_count", key], ascending=[False, True])
        return int(ordered[key].iloc[0])
