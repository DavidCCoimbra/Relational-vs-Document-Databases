from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.benchmark.concurrency.dtos.WorkloadDataDto import WorkloadDataDto
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
from reldoc.workload.model.Ids import MovieId, PersonId, UserId

if TYPE_CHECKING:
    from reldoc.framework.core.config.Settings import Settings


class WorkloadDataLoader:
    @staticmethod
    def load(settings: Settings) -> WorkloadDataDto:
        tables = ParquetStore(settings.app.clean_dir).read(["movies", "users", "cast_credits"])
        movies = tables["movies"]
        by_popularity = movies.sort_values(["rating_count", "movie_id"], ascending=[False, True])
        people = sorted(set(tables["cast_credits"]["person_id"].tolist()))
        return WorkloadDataDto(
            movies=tuple(MovieId(movie) for movie in movies["movie_id"].tolist()),
            popular_movies=tuple(MovieId(movie) for movie in by_popularity["movie_id"].tolist()),
            users=tuple(UserId(user) for user in tables["users"]["user_id"].tolist()),
            people=tuple(PersonId(person) for person in people),
        )
