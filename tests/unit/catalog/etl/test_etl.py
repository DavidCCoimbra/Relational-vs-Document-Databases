from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

import pandas as pd
import pytest

from reldoc.catalog.etl.BuildMoviesTransformer import BuildMoviesTransformer
from reldoc.catalog.etl.CleanMoviesTransformer import CleanMoviesTransformer
from reldoc.catalog.etl.TmdbCellParser import TmdbCellParser
from reldoc.catalog.etl.TmdbExtractor import TmdbExtractor
from reldoc.framework.core.config.enums.DataLevel import DataLevel
from reldoc.framework.etl.dtos.RunContextDto import RunContextDto

if TYPE_CHECKING:
    from pathlib import Path

CONTEXT = RunContextDto(seed=42, level=DataLevel.BASE, code_version="test")


# --- TmdbExtractor ----------------------------------------------------------


def test_the_extractor_reads_both_files_as_text(tmp_path: Path) -> None:
    (tmp_path / "movies_metadata.csv").write_text("id,budget\n862,30000000\n", encoding="utf-8")
    (tmp_path / "keywords.csv").write_text("id,keywords\n862,[]\n", encoding="utf-8")
    extractor = TmdbExtractor(tmp_path)

    tables = extractor.extract()

    assert extractor.source == "tmdb"
    assert [path.name for path in extractor.inputs] == ["movies_metadata.csv", "keywords.csv"]
    assert sorted(tables) == ["raw_keywords", "raw_movies"]
    assert tables["raw_movies"]["budget"].tolist() == ["30000000"]


# --- TmdbCellParser --------------------------------------------------------------


def test_pairs_parses_a_text_list_of_id_and_name() -> None:
    cell = "[{'id': 16, 'name': 'Animation'}, {'id': '35', 'name': 'Comedy'}]"

    assert TmdbCellParser.pairs(cell) == [
        {"id": 16, "name": "Animation"},
        {"id": 35, "name": "Comedy"},
    ]


def test_pairs_of_an_empty_cell_is_an_empty_list() -> None:
    assert TmdbCellParser.pairs(float("nan")) == []


def test_collection_parses_a_text_dict() -> None:
    cell = "{'id': 10194, 'name': 'Toy Story Collection', 'poster_path': '/x.jpg'}"

    assert TmdbCellParser.collection(cell) == {"id": 10194, "name": "Toy Story Collection"}


@pytest.mark.parametrize("cell", [float("nan"), "[]", "0"])
def test_collection_is_none_when_the_movie_is_in_none(cell: object) -> None:
    assert TmdbCellParser.collection(cell) is None


def test_positive_int_turns_zero_and_garbage_into_null() -> None:
    result = TmdbCellParser.positive_int(pd.Series(["120", "0", "abc", "89.6"]))

    assert result.tolist() == [120, pd.NA, pd.NA, 90]
    assert str(result.dtype) == "Int64"


# --- CleanMoviesTransformer -------------------------------------------------


def test_clean_movies_drops_corrupted_and_repeated_ids() -> None:
    raw = pd.DataFrame({"id": ["862", "1997-08-20", "862", "8844"], "title": list("abcd")})

    clean = CleanMoviesTransformer().transform({"raw_movies": raw}, CONTEXT)["clean_movies"]

    assert clean["movie_id"].tolist() == [862, 8844]
    assert clean["title"].tolist() == ["a", "d"]
    assert str(clean["movie_id"].dtype) == "int64"


def test_clean_movies_keeps_the_other_tables() -> None:
    tables = {"raw_movies": pd.DataFrame({"id": ["1"]}), "other": pd.DataFrame()}

    assert "other" in CleanMoviesTransformer().transform(tables, CONTEXT)


# --- BuildMoviesTransformer -------------------------------------------------


def raw_tables() -> dict[str, pd.DataFrame]:
    clean = pd.DataFrame(
        {
            "movie_id": [8844, 862, 999],
            "imdb_id": ["tt0113497", "tt0114709", "tt9"],
            "title": [None, "Toy Story", "Out of scope"],
            "original_title": ["Jumanji", "Toy Story", "x"],
            "original_language": ["en", "en", "en"],
            "release_date": ["not a date", "1995-10-30", None],
            "status": ["Released"] * 3,
            "runtime": ["104", "81", "0"],
            "budget": ["65000000", "30000000", "0"],
            "revenue": ["0", "373554033", "0"],
            "overview": ["o"] * 3,
            "tagline": [None] * 3,
            "homepage": [None] * 3,
            "poster_path": [None] * 3,
            "adult": ["False", "False", "True"],
            "vote_average": ["6.9", "7.7", None],
            "vote_count": ["2413", "5415", None],
            "popularity": ["17.0", "21.9", None],
            "belongs_to_collection": [None, "{'id': 10194, 'name': 'Toy Story Collection'}", None],
            "genres": ["[]", "[{'id': 16, 'name': 'Animation'}]", "[]"],
            "production_companies": ["[]", "[{'id': 3, 'name': 'Pixar'}]", "[]"],
        }
    )
    return {
        "clean_movies": clean,
        "movie_links": pd.DataFrame({"movie_id": [862, 8844], "movielens_id": [1, 2]}),
        "movie_totals": pd.DataFrame(
            {"movie_id": [862, 8844], "rating_count": [2, 1], "rating_sum": [9.0, 3.5]}
        ),
        "raw_keywords": pd.DataFrame(
            {
                "id": ["862", "862"],
                "keywords": ["[{'id': 931, 'name': 'jealousy'}]", "[]"],
            }
        ),
    }


@pytest.fixture
def built() -> pd.DataFrame:
    return BuildMoviesTransformer().transform(raw_tables(), CONTEXT)["movies"]


def test_only_movies_with_links_and_totals_are_in_scope(built: pd.DataFrame) -> None:
    assert built["movie_id"].tolist() == [862, 8844]


def test_the_ratings_totals_are_joined(built: pd.DataFrame) -> None:
    assert built["movielens_id"].tolist() == [1, 2]
    assert built["rating_count"].tolist() == [2, 1]


def test_a_missing_title_falls_back_to_the_original_title(built: pd.DataFrame) -> None:
    assert built["title"].tolist() == ["Toy Story", "Jumanji"]


def test_dates_are_parsed_and_bad_ones_become_null(built: pd.DataFrame) -> None:
    assert built["release_date"].tolist() == [date(1995, 10, 30), None]


def test_zero_money_means_unknown(built: pd.DataFrame) -> None:
    assert built["budget"].tolist() == [30_000_000, 65_000_000]
    assert built["revenue"].tolist() == [373_554_033, pd.NA]


def test_adult_is_a_boolean(built: pd.DataFrame) -> None:
    assert built["adult"].tolist() == [False, False]


def test_nested_lists_are_parsed(built: pd.DataFrame) -> None:
    toy_story = built.iloc[0]

    assert toy_story["collection"] == {"id": 10194, "name": "Toy Story Collection"}
    assert toy_story["genres"] == [{"id": 16, "name": "Animation"}]
    assert toy_story["companies"] == [{"id": 3, "name": "Pixar"}]
    assert toy_story["keywords"] == [{"id": 931, "name": "jealousy"}]


def test_a_movie_without_keywords_gets_an_empty_list(built: pd.DataFrame) -> None:
    assert built.iloc[1]["keywords"] == []
    assert built.iloc[1]["collection"] is None
