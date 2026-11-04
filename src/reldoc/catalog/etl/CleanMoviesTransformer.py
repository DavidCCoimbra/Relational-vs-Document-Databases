from __future__ import annotations

from typing import TYPE_CHECKING, override

import pandas as pd

from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.RunContext import RunContext
    from reldoc.framework.etl.contracts.TableSet import TableSet


class CleanMoviesTransformer(ITransformer):
    @property
    @override
    def name(self) -> str:
        return "clean_movies"

    @override
    def transform(self, tables: TableSet, context: RunContext) -> TableSet:
        movies = tables["raw_movies"].copy()
        movies["movie_id"] = pd.to_numeric(movies["id"], errors="coerce")
        movies = movies.dropna(subset=["movie_id"]).drop_duplicates("movie_id")
        movies["movie_id"] = movies["movie_id"].astype("int64")
        return {**tables, "clean_movies": movies}
