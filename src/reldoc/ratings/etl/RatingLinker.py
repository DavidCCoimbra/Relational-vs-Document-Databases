from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.ratings.etl.dtos.LinkedRatingsDto import LinkedRatingsDto

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet


class RatingLinker:
    @staticmethod
    def link(tables: TableSet) -> LinkedRatingsDto:
        links = tables["raw_links"].dropna(subset=["tmdbId"]).copy()
        links["movie_id"] = links["tmdbId"].astype("int64")

        known = set(tables["clean_movies"]["movie_id"])
        links = links[links["movie_id"].isin(known)].drop_duplicates("movie_id", keep=False)

        to_tmdb = dict(zip(links["movieId"], links["movie_id"], strict=True))
        raw = tables["raw_ratings"]

        return LinkedRatingsDto(links, raw[raw["movieId"].isin(to_tmdb)], to_tmdb)
