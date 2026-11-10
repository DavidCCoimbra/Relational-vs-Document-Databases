from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

import pandas as pd

from reldoc.credits.CreditRules import CreditRules
from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto


class EmbedCreditsSubsetTransformer(ITransformer):
    @property
    @override
    def name(self) -> str:
        return "embed_credits_subset"

    @override
    def transform(self, tables: TableSet, context: RunContextDto) -> TableSet:
        main_cast = self._main_cast(tables)
        directors = self._directors(tables)

        movies = tables["movies"].copy()
        movies["main_cast"] = self._lists_for(movies["movie_id"], main_cast)
        movies["directors"] = self._lists_for(movies["movie_id"], directors)

        return {**tables, "movies": movies}

    @classmethod
    def _main_cast(cls, tables: TableSet) -> pd.Series[Any]:
        cast = tables["named_cast"].sort_values(["movie_id", "order", "person_id", "character"])
        return (
            cast.groupby("movie_id")
            .head(CreditRules.MAIN_CAST_SIZE)
            .groupby("movie_id")[["person_id", "name", "character", "order"]]
            .apply(cls._records)
        )

    @classmethod
    def _directors(cls, tables: TableSet) -> pd.Series[Any]:
        crew = tables["named_crew"]
        return (
            crew[crew["job"] == CreditRules.DIRECTOR_JOB]
            .sort_values(["movie_id", "person_id"])
            .groupby("movie_id")[["person_id", "name"]]
            .apply(cls._records)
        )

    @staticmethod
    def _records(group: pd.DataFrame) -> list[dict[Any, Any]]:
        return group.to_dict("records")

    @staticmethod
    def _lists_for(movie_ids: pd.Series[int], lists: pd.Series[Any]) -> pd.Series[Any]:
        by_movie = lists.to_dict()
        values = [by_movie.get(movie, []) for movie in movie_ids]
        return pd.Series(values, index=movie_ids.index, dtype=object)
