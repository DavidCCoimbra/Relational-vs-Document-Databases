from __future__ import annotations

from typing import TYPE_CHECKING, override

import pandas as pd

from reldoc.framework.etl.contracts.ITransformer import ITransformer
from reldoc.ratings.etl.RatingLinker import RatingLinker
from reldoc.ratings.etl.UserSampler import UserSampler

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto


class SampleRatingsTransformer(ITransformer):
    @property
    @override
    def name(self) -> str:
        return "sample_ratings"

    @override
    def transform(self, tables: TableSet, context: RunContextDto) -> TableSet:
        linked = RatingLinker.link(tables)
        sample = UserSampler.whole_users(linked.ratings, context.level.rating_target, context.seed)

        ratings = pd.DataFrame(
            {
                "user_id": sample["userId"].astype("int64"),
                "movie_id": sample["movieId"].map(linked.to_tmdb).astype("int64"),
                "rating": sample["rating"].astype("float64"),
                "rated_at": pd.to_datetime(sample["timestamp"], unit="s"),
            }
        ).sort_values(["user_id", "movie_id"], ignore_index=True)

        return {
            **tables,
            "ratings": ratings,
            "users": self._totals(ratings, "user_id"),
            "movie_totals": self._totals(ratings, "movie_id"),
            "movie_links": linked.links.rename(columns={"movieId": "movielens_id"})[
                ["movie_id", "movielens_id"]
            ].astype("int64"),
        }

    @staticmethod
    def _totals(ratings: pd.DataFrame, key: str) -> pd.DataFrame:
        grouped = ratings.groupby(key, sort=True)["rating"]

        return pd.DataFrame(
            {"rating_count": grouped.size().astype("int64"), "rating_sum": grouped.sum()}
        ).reset_index()
