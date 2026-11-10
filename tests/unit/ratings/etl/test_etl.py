from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd
import pytest

from reldoc.framework.core.config.enums.DataLevel import DataLevel
from reldoc.framework.etl.dtos.RunContextDto import RunContextDto
from reldoc.ratings.etl.CitiesExtractor import CitiesExtractor
from reldoc.ratings.etl.LocateUsersTransformer import LocateUsersTransformer
from reldoc.ratings.etl.MovieLensExtractor import MovieLensExtractor
from reldoc.ratings.etl.RatingLinker import RatingLinker
from reldoc.ratings.etl.SampleRatingsTransformer import SampleRatingsTransformer
from reldoc.ratings.etl.UserSampler import UserSampler

if TYPE_CHECKING:
    from pathlib import Path


def raw_tables() -> dict[str, pd.DataFrame]:
    """Users 1-3 rate MovieLens movies 10, 20, 30, 40. Movie 30 has no TMDB id, and 40 shares
    the TMDB id of 20, so only 10 is a clean 1:1 link... plus 20 is ambiguous with 40."""
    return {
        "raw_ratings": pd.DataFrame(
            {
                "userId": [1, 1, 2, 2, 2, 3],
                "movieId": [10, 20, 10, 30, 40, 10],
                "rating": [4.0, 3.5, 5.0, 2.0, 1.0, 3.0],
                "timestamp": [0, 60, 120, 180, 240, 300],
            }
        ),
        "raw_links": pd.DataFrame(
            {
                "movieId": [10, 20, 30, 40, 50],
                "tmdbId": pd.array([862, 8844, None, 8844, 999], dtype="Int64"),
            }
        ),
        "clean_movies": pd.DataFrame({"movie_id": [862, 8844, 999]}),
    }


def context(level: DataLevel = DataLevel.BASE, seed: int = 42) -> RunContextDto:
    return RunContextDto(seed=seed, level=level, code_version="test")


# --- MovieLensExtractor -----------------------------------------------------


def test_the_extractor_reads_ratings_and_links(tmp_path: Path) -> None:
    (tmp_path / "ratings.csv").write_text("userId,movieId,rating,timestamp\n1,10,4.0,0\n", "utf-8")
    (tmp_path / "links.csv").write_text("movieId,imdbId,tmdbId\n10,114709,862\n30,1,\n", "utf-8")
    extractor = MovieLensExtractor(tmp_path)

    tables = extractor.extract()

    assert extractor.source == "movielens"
    assert sorted(tables) == ["raw_links", "raw_ratings"]
    assert str(tables["raw_links"]["tmdbId"].dtype) == "Int64"
    assert tables["raw_links"]["tmdbId"].isna().tolist() == [False, True]


# --- RatingLinker -----------------------------------------------------------


def test_only_1_to_1_links_to_known_movies_are_kept() -> None:
    linked = RatingLinker.link(raw_tables())

    assert linked.to_tmdb == {10: 862, 50: 999}


def test_ratings_of_unlinked_or_ambiguous_movies_are_left_out() -> None:
    linked = RatingLinker.link(raw_tables())

    assert sorted(set(linked.ratings["movieId"])) == [10]
    assert len(linked.ratings) == 3


# --- UserSampler ------------------------------------------------------------


def ratings_per_user(counts: dict[int, int]) -> pd.DataFrame:
    return pd.DataFrame({"userId": [user for user, n in counts.items() for _ in range(n)]})


def test_a_target_above_the_total_keeps_everyone() -> None:
    linked = ratings_per_user({1: 3, 2: 5})

    assert len(UserSampler.whole_users(linked, 100, seed=1)) == 8


def test_users_are_taken_whole_and_never_beyond_the_target() -> None:
    counts = {1: 3, 2: 5, 3: 2, 4: 4}
    linked = ratings_per_user(counts)

    sample = UserSampler.whole_users(linked, 7, seed=1)

    per_user = sample.groupby("userId").size()
    assert per_user.sum() <= 7
    assert all(per_user.loc[user] == counts[user] for user in counts if user in per_user.index)


def test_the_same_seed_draws_the_same_users() -> None:
    linked = ratings_per_user({user: 1 + user % 4 for user in range(50)})

    first = UserSampler.whole_users(linked, 40, seed=7)
    second = UserSampler.whole_users(linked, 40, seed=7)

    assert first.equals(second)


def test_a_bigger_level_contains_the_smaller_one() -> None:
    linked = ratings_per_user(dict.fromkeys(range(100), 1))

    small = set(UserSampler.whole_users(linked, 10, seed=3)["userId"])
    big = set(UserSampler.whole_users(linked, 30, seed=3)["userId"])

    assert small <= big


# --- SampleRatingsTransformer -----------------------------------------------


@pytest.fixture
def sampled() -> dict[str, pd.DataFrame]:
    return dict(SampleRatingsTransformer().transform(raw_tables(), context()))


def test_ratings_use_tmdb_ids_and_proper_types(sampled: dict[str, pd.DataFrame]) -> None:
    ratings = sampled["ratings"]

    assert ratings["movie_id"].tolist() == [862, 862, 862]
    assert ratings["user_id"].tolist() == [1, 2, 3]
    assert str(ratings["rated_at"].dtype).startswith("datetime64")


def test_totals_per_user_and_per_movie(sampled: dict[str, pd.DataFrame]) -> None:
    users = sampled["users"].set_index("user_id")
    movies = sampled["movie_totals"].set_index("movie_id")

    assert users.loc[2, "rating_count"] == 1
    assert movies.loc[862, "rating_count"] == 3
    assert movies.loc[862, "rating_sum"] == 12.0


def test_the_links_are_handed_to_the_catalog(sampled: dict[str, pd.DataFrame]) -> None:
    links = sampled["movie_links"]

    assert list(links.columns) == ["movie_id", "movielens_id"]
    assert sorted(links["movie_id"]) == [862, 999]


# --- CitiesExtractor and LocateUsersTransformer -----------------------------

CITIES = pd.DataFrame(
    {
        "name": ["Lisboa", "Porto", "Nowhere"],
        "country": ["PT", "PT", "XX"],
        "population": [500_000, 250_000, 0],
        "latitude": [38.72, 41.15, 0.0],
        "longitude": [-9.14, -8.61, 0.0],
    }
)


def located(seed: int = 42) -> pd.DataFrame:
    users = pd.DataFrame({"user_id": range(1, 301), "rating_count": 1, "rating_sum": 4.0})
    context = RunContextDto(seed=seed, level=DataLevel.BASE, code_version="test")
    return LocateUsersTransformer().transform({"users": users, "raw_cities": CITIES}, context)[
        "users"
    ]


def test_the_extractor_keeps_the_city_columns_in_english(tmp_path: Path) -> None:
    (tmp_path / CitiesExtractor.FILE).write_text(
        "Città,Paese,ISO2,Regione,Popolazione,Latitudine,Longitudine,Fuso orario,Capitale\n"
        "Lisboa,Portugal,PT,14,517802,38.71667,-9.13333,Europe/Lisbon,Sì\n",
        encoding="utf-8",
    )

    [cities] = CitiesExtractor(tmp_path).extract().values()

    assert list(cities.columns) == ["name", "country", "population", "latitude", "longitude"]
    assert cities.loc[0, "name"] == "Lisboa"


def test_every_user_gets_a_location_near_a_city() -> None:
    users = located()

    near_lisbon = (users["latitude"] - 38.72).abs() < 1
    near_porto = (users["latitude"] - 41.15).abs() < 1
    assert users["longitude"].notna().all()
    assert (near_lisbon | near_porto).all()
    assert near_lisbon.sum() > near_porto.sum()


def test_the_same_seed_gives_the_same_locations() -> None:
    pd.testing.assert_frame_equal(located(7), located(7))
    assert not located(7).equals(located(8))


def test_only_the_biggest_cities_get_users(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(LocateUsersTransformer, "BIGGEST_CITIES", 1)

    users = located()

    assert ((users["latitude"] - 38.72).abs() < 1).all()
