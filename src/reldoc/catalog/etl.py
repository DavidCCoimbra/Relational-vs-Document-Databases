"""Catalog ETL (TMDB): movies, genres, production companies, keywords and collections."""

from __future__ import annotations

import ast
from typing import TYPE_CHECKING, Any, override

import pandas as pd

from bda.etl.contracts import Extractor, Transformer

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from bda.etl.contracts import RunContext, TableSet


class TmdbExtractor(Extractor):
    def __init__(self, raw_dir: Path) -> None:
        self._metadata = raw_dir / "movies_metadata.csv"
        self._keywords = raw_dir / "keywords.csv"

    @property
    @override
    def source(self) -> str:
        return "tmdb"

    @property
    @override
    def inputs(self) -> Sequence[Path]:
        return [self._metadata, self._keywords]

    @override
    def extract(self) -> TableSet:
        return {
            "raw_movies": pd.read_csv(self._metadata, dtype=str),
            "raw_keywords": pd.read_csv(self._keywords, dtype=str),
        }


def _pairs(value: Any) -> list[dict[str, Any]]:  # noqa: ANN401 - CSV cell
    """Text list to `[{id, name}]`. Empty when the cell has nothing."""
    if not isinstance(value, str):
        return []
    return [{"id": int(item["id"]), "name": item["name"]} for item in ast.literal_eval(value)]


def _collection(value: Any) -> dict[str, Any] | None:  # noqa: ANN401 - CSV cell
    parsed = ast.literal_eval(value) if isinstance(value, str) else None
    if not isinstance(parsed, dict):
        return None
    return {"id": int(parsed["id"]), "name": parsed["name"]}


def _positive_int(series: pd.Series[str]) -> pd.Series[int]:
    """Integer with 0 turned into null: in the source, 0 means unknown."""
    numbers = pd.to_numeric(series, errors="coerce")
    return numbers.where(numbers > 0).round().astype("Int64")


class CleanMovies(Transformer):
    """Drops the corrupted rows (a date in place of the `id`) and the repeated `id`s."""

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


class BuildMovies(Transformer):
    """The in-scope movies, with types, totals and nested lists (ADRs 0004, 0006 and 0013)."""

    @property
    @override
    def name(self) -> str:
        return "build_movies"

    @override
    def transform(self, tables: TableSet, context: RunContext) -> TableSet:
        source = tables["clean_movies"].merge(tables["movie_links"], on="movie_id")
        source = source.merge(tables["movie_totals"], on="movie_id")
        source = source.sort_values("movie_id", ignore_index=True)
        keywords = tables["raw_keywords"].copy()
        keywords["movie_id"] = keywords["id"].astype("int64")
        keywords = keywords.drop_duplicates("movie_id")
        source = source.merge(keywords[["movie_id", "keywords"]], on="movie_id", how="left")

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
                "runtime": _positive_int(source["runtime"]),
                "budget": _positive_int(source["budget"]),
                "revenue": _positive_int(source["revenue"]),
                "overview": source["overview"],
                "tagline": source["tagline"],
                "homepage": source["homepage"],
                "poster_path": source["poster_path"],
                "adult": source["adult"] == "True",
                # Optional (ADRs 0013 and 0016): a few source rows above 100k have none.
                "tmdb_vote_average": pd.to_numeric(source["vote_average"], errors="coerce"),
                "tmdb_vote_count": pd.to_numeric(source["vote_count"], errors="coerce")
                .round()
                .astype("Int64"),
                "tmdb_popularity": pd.to_numeric(source["popularity"], errors="coerce"),
                "rating_count": source["rating_count"],
                "rating_sum": source["rating_sum"],
                "collection": source["belongs_to_collection"].map(_collection),
                "genres": source["genres"].map(_pairs),
                "companies": source["production_companies"].map(_pairs),
                "keywords": source["keywords"].map(_pairs),
            }
        )
        return {**tables, "movies": movies}
