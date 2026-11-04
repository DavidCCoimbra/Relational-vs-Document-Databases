"""Credits ETL (TMDB): people, cast, crew and the subset embedded in the movie."""

from __future__ import annotations

import ast
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from typing import TYPE_CHECKING, Any, override

import pandas as pd

from bda.etl.contracts import IExtractor, ITransformer

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from bda.etl.contracts import RunContext, TableSet

MAIN_CAST_SIZE = 10
"""Cast embedded in the movie (ADR 0016)."""

_UNKNOWN_GENDER = 0
PARSE_CHUNK = 128
PARALLEL_CUTOFF_MOVIES = 2_000
"""Below this, creating processes costs more than parsing. Chosen by `make bench-thresholds`."""


class CreditsExtractor(IExtractor):
    def __init__(self, raw_dir: Path) -> None:
        self._credits = raw_dir / "credits.csv"

    @property
    @override
    def source(self) -> str:
        return "tmdb_credits"

    @property
    @override
    def inputs(self) -> Sequence[Path]:
        return [self._credits]

    @override
    def extract(self) -> TableSet:
        return {"raw_credits": pd.read_csv(self._credits, dtype={"id": "int64"})}


def _most_frequent(rows: pd.DataFrame, column: str) -> pd.Series[Any]:
    """Per person, the most frequent value and, on a tie, the first in order (ADR 0016)."""
    counts = rows.groupby(["person_id", column]).size().reset_index(name="frequency")
    ranked = counts.sort_values(["person_id", "frequency", column], ascending=[True, False, True])
    return ranked.drop_duplicates("person_id").set_index("person_id")[column]


def _parse_movie(credits_row: tuple[int, str, str]) -> tuple[list[Any], list[Any]]:
    """The kernel: a movie depends on no other, so the execution order is free."""
    movie, cast_text, crew_text = credits_row
    return (
        [{"movie_id": movie, **person} for person in ast.literal_eval(cast_text)],
        [{"movie_id": movie, **person} for person in ast.literal_eval(crew_text)],
    )


def parse_all(
    rows: list[tuple[int, str, str]],
    workers: int,
    *,
    cutoff: int | None = None,
    chunk: int | None = None,
) -> list[tuple[list[Any], list[Any]]]:
    """With several workers it uses processes: parsing is CPU-bound and threads have the GIL.

    `map` returns the results in input order, so the result does not change. `cutoff` and `chunk`
    only exist so `bda bench-thresholds` can sweep values.
    """
    threshold = PARALLEL_CUTOFF_MOVIES if cutoff is None else cutoff
    if workers == 1 or len(rows) < threshold:
        return [_parse_movie(row) for row in rows]
    # Fork the other processes, compute in this one, join at the end: this process works too.
    own_share = len(rows) // workers
    split = len(rows) - own_share
    spawn = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=workers - 1, mp_context=spawn) as pool:
        forked = pool.map(_parse_movie, rows[:split], chunksize=chunk or PARSE_CHUNK)
        computed = [_parse_movie(row) for row in rows[split:]]
        return [*forked, *computed]


class BuildCredits(ITransformer):
    """Cast, crew and people of the in-scope movies."""

    @property
    @override
    def name(self) -> str:
        return "build_credits"

    @override
    def transform(self, tables: TableSet, context: RunContext) -> TableSet:
        scope = set(tables["movie_links"]["movie_id"]) & set(tables["movie_totals"]["movie_id"])
        raw = tables["raw_credits"].drop_duplicates("id")
        raw = raw[raw["id"].isin(scope)]

        rows = list(zip(raw["id"].tolist(), raw["cast"], raw["crew"], strict=True))
        cast: list[dict[str, Any]] = []
        crew: list[dict[str, Any]] = []
        for movie_cast, movie_crew in parse_all(rows, context.workers):
            cast.extend(movie_cast)
            crew.extend(movie_crew)
        cast_df = pd.DataFrame(cast).rename(columns={"id": "person_id"})
        crew_df = pd.DataFrame(crew).rename(columns={"id": "person_id"})

        return {
            **tables,
            "people": _people(cast_df, crew_df),
            "cast_credits": cast_df[
                ["credit_id", "movie_id", "person_id", "character", "order"]
            ].sort_values("credit_id", ignore_index=True),
            "crew_credits": crew_df[
                ["credit_id", "movie_id", "person_id", "department", "job"]
            ].sort_values("credit_id", ignore_index=True),
            "named_cast": cast_df[["movie_id", "person_id", "name", "character", "order"]],
            "named_crew": crew_df[["movie_id", "person_id", "name", "job"]],
        }


def _people(cast: pd.DataFrame, crew: pd.DataFrame) -> pd.DataFrame:
    everyone = pd.concat(
        [cast[["person_id", "name", "gender"]], crew[["person_id", "name", "gender"]]]
    )
    known = everyone[everyone["gender"] != _UNKNOWN_GENDER]
    names = _most_frequent(everyone, "name")
    genders = _most_frequent(known, "gender")
    people = names.to_frame().join(genders).reset_index()
    people["gender"] = people["gender"].astype("Int64")
    return people


class EmbedCreditsSubset(ITransformer):
    """The first 10 of the cast and the directors, for the movie page (ADR 0016)."""

    @property
    @override
    def name(self) -> str:
        return "embed_credits_subset"

    @override
    def transform(self, tables: TableSet, context: RunContext) -> TableSet:
        cast = tables["named_cast"].sort_values(["movie_id", "order", "person_id", "character"])
        main_cast = (
            cast.groupby("movie_id")
            .head(MAIN_CAST_SIZE)
            .groupby("movie_id")[["person_id", "name", "character", "order"]]
            .apply(lambda rows: rows.to_dict("records"))
        )
        crew = tables["named_crew"]
        directors = (
            crew[crew["job"] == "Director"]
            .sort_values(["movie_id", "person_id"])
            .groupby("movie_id")[["person_id", "name"]]
            .apply(lambda rows: rows.to_dict("records"))
        )
        movies = tables["movies"].copy()
        movies["main_cast"] = _lists_for(movies["movie_id"], main_cast)
        movies["directors"] = _lists_for(movies["movie_id"], directors)
        return {**tables, "movies": movies}


def _lists_for(movie_ids: pd.Series[int], lists: pd.Series[Any]) -> pd.Series[Any]:
    by_movie = lists.to_dict()
    values = [by_movie.get(movie, []) for movie in movie_ids]
    return pd.Series(values, index=movie_ids.index, dtype=object)
