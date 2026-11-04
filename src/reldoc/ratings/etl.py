"""Ratings ETL (MovieLens): sampling, ID translation and totals."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

import pandas as pd

from bda.etl.contracts import IExtractor, ITransformer

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from bda.etl.contracts import RunContext, TableSet


class MovieLensExtractor(IExtractor):
    def __init__(self, raw_dir: Path) -> None:
        self._ratings = raw_dir / "ratings.csv"
        self._links = raw_dir / "links.csv"

    @property
    @override
    def source(self) -> str:
        return "movielens"

    @property
    @override
    def inputs(self) -> Sequence[Path]:
        return [self._ratings, self._links]

    @override
    def extract(self) -> TableSet:
        return {
            "raw_ratings": pd.read_csv(self._ratings),
            "raw_links": pd.read_csv(self._links, dtype={"tmdbId": "Int64"}),
        }


def whole_users(linked: pd.DataFrame, target: int | None, seed: int) -> pd.DataFrame:
    """Whole users, in random order, skipping the ones that no longer fit (ADR 0004).

    With the same seed the order is the same, so each level contains the smaller ones (ADR 0009).
    """
    if target is None:
        return linked
    counts = linked.groupby("userId").size().sample(frac=1, random_state=seed)
    chosen: list[int] = []
    total = 0
    for user, ratings in counts.items():
        if total + ratings <= target:
            chosen.append(int(str(user)))
            total += int(ratings)
        if total == target:
            break
    return linked[linked["userId"].isin(chosen)]


def link_ratings(
    tables: TableSet,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[int, int]]:
    """The 1:1 links to the metadata, the ratings that use them, and MovieLens id -> TMDB id.

    The population every sample is drawn from: ratings of movies with no link, or with a TMDB id
    shared by two MovieLens movies, are left out (ADR 0004).
    """
    links = tables["raw_links"].dropna(subset=["tmdbId"]).copy()
    links["movie_id"] = links["tmdbId"].astype("int64")
    known = set(tables["clean_movies"]["movie_id"])
    links = links[links["movie_id"].isin(known)].drop_duplicates("movie_id", keep=False)
    to_tmdb = dict(zip(links["movieId"], links["movie_id"], strict=True))
    raw = tables["raw_ratings"]
    return links, raw[raw["movieId"].isin(to_tmdb)], to_tmdb


class SampleRatings(ITransformer):
    """Only counts what links 1:1 to the metadata; the rest would have no movie or be ambiguous."""

    @property
    @override
    def name(self) -> str:
        return "sample_ratings"

    @override
    def transform(self, tables: TableSet, context: RunContext) -> TableSet:
        links, linked, to_tmdb = link_ratings(tables)
        sample = whole_users(linked, context.level.rating_target, context.seed)

        ratings = pd.DataFrame(
            {
                "user_id": sample["userId"].astype("int64"),
                "movie_id": sample["movieId"].map(to_tmdb).astype("int64"),
                "rating": sample["rating"].astype("float64"),
                "rated_at": pd.to_datetime(sample["timestamp"], unit="s"),
            }
        ).sort_values(["user_id", "movie_id"], ignore_index=True)

        return {
            **tables,
            "ratings": ratings,
            "users": _totals(ratings, "user_id"),
            "movie_totals": _totals(ratings, "movie_id"),
            "movie_links": links.rename(columns={"movieId": "movielens_id"})[
                ["movie_id", "movielens_id"]
            ].astype("int64"),
        }


def _totals(ratings: pd.DataFrame, key: str) -> pd.DataFrame:
    grouped = ratings.groupby(key, sort=True)["rating"]
    return pd.DataFrame(
        {"rating_count": grouped.size().astype("int64"), "rating_sum": grouped.sum()}
    ).reset_index()
