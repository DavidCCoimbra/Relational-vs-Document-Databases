from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, override

import pandas as pd

from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.RunContext import RunContext
    from reldoc.framework.etl.contracts.TableSet import TableSet


class EmbedCreditsSubsetTransformer(ITransformer):
    MAIN_CAST_SIZE: ClassVar[int] = 10
    DIRECTOR_JOB: ClassVar[str] = "Director"

    @property
    @override
    def name(self) -> str:
        return "embed_credits_subset"

    @override
    def transform(self, tables: TableSet, context: RunContext) -> TableSet:
        cast = tables["named_cast"].sort_values(["movie_id", "order", "person_id", "character"])

        main_cast = (
            cast.groupby("movie_id")
            .head(self.MAIN_CAST_SIZE)
            .groupby("movie_id")[["person_id", "name", "character", "order"]]
            .apply(lambda rows: rows.to_dict("records"))
        )

        crew = tables["named_crew"]

        directors = (
            crew[crew["job"] == self.DIRECTOR_JOB]
            .sort_values(["movie_id", "person_id"])
            .groupby("movie_id")[["person_id", "name"]]
            .apply(lambda rows: rows.to_dict("records"))
        )

        movies = tables["movies"].copy()
        movies["main_cast"] = self._lists_for(movies["movie_id"], main_cast)
        movies["directors"] = self._lists_for(movies["movie_id"], directors)

        return {**tables, "movies": movies}

    @staticmethod
    def _lists_for(movie_ids: pd.Series[int], lists: pd.Series[Any]) -> pd.Series[Any]:
        by_movie = lists.to_dict()
        values = [by_movie.get(movie, []) for movie in movie_ids]
        return pd.Series(values, index=movie_ids.index, dtype=object)
