from __future__ import annotations

from typing import TYPE_CHECKING, override

import pandas as pd

from reldoc.catalog.etl.TmdbCellParser import TmdbCellParser
from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto


class BuildMoviesTransformer(ITransformer):
    @property
    @override
    def name(self) -> str:
        return "build_movies"

    @override
    def transform(self, tables: TableSet, context: RunContextDto) -> TableSet:
        source = self._joined_source(tables)
        released = pd.to_datetime(source["release_date"], errors="coerce")

        movies = pd.DataFrame(
            {
                "movie_id": source["movie_id"],
                "movielens_id": source["movielens_id"],
                "imdb_id": source["imdb_id"],
                "title": source["title"].fillna(source["original_title"]),
                "original_title": source["original_title"],
                "original_language": source["original_language"],
                "release_date": released.dt.date.astype(object).where(released.notna(), None),
                "status": source["status"],
                "runtime": TmdbCellParser.positive_int(source["runtime"]),
                "budget": TmdbCellParser.positive_int(source["budget"]),
                "revenue": TmdbCellParser.positive_int(source["revenue"]),
                "overview": source["overview"],
                "tagline": source["tagline"],
                "homepage": source["homepage"],
                "poster_path": source["poster_path"],
                "adult": source["adult"] == "True",
                "tmdb_vote_average": pd.to_numeric(source["vote_average"], errors="coerce"),
                "tmdb_vote_count": pd.to_numeric(source["vote_count"], errors="coerce")
                .round()
                .astype("Int64"),
                "tmdb_popularity": pd.to_numeric(source["popularity"], errors="coerce"),
                "rating_count": source["rating_count"],
                "rating_sum": source["rating_sum"],
                "collection": source["belongs_to_collection"].map(TmdbCellParser.collection),
                "genres": source["genres"].map(TmdbCellParser.pairs),
                "companies": source["production_companies"].map(TmdbCellParser.pairs),
                "keywords": source["keywords"].map(TmdbCellParser.pairs),
            }
        )

        return {**tables, "movies": movies}

    @staticmethod
    def _joined_source(tables: TableSet) -> pd.DataFrame:
        source = tables["clean_movies"].merge(tables["movie_links"], on="movie_id")
        source = source.merge(tables["movie_totals"], on="movie_id")
        source = source.sort_values("movie_id", ignore_index=True)
        keywords = tables["raw_keywords"].copy()
        keywords["movie_id"] = keywords["id"].astype("int64")
        keywords = keywords.drop_duplicates("movie_id")
        return source.merge(keywords[["movie_id", "keywords"]], on="movie_id", how="left")
