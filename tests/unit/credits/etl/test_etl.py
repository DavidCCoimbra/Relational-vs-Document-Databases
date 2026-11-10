from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd
import pytest

from reldoc.credits.CreditRules import CreditRules
from reldoc.credits.enums.Gender import Gender
from reldoc.credits.etl.BuildCreditsTransformer import BuildCreditsTransformer
from reldoc.credits.etl.CreditsExtractor import CreditsExtractor
from reldoc.credits.etl.CreditsParser import CreditsParser, CreditsRow
from reldoc.credits.etl.EmbedCreditsSubsetTransformer import EmbedCreditsSubsetTransformer
from reldoc.framework.core.config.enums.DataLevel import DataLevel
from reldoc.framework.etl.dtos.RunContextDto import RunContextDto

if TYPE_CHECKING:
    from pathlib import Path

CONTEXT = RunContextDto(seed=42, level=DataLevel.BASE, code_version="test")


def person(pid: int, name: str, gender: int, **extra: object) -> dict[str, object]:
    return {"id": pid, "name": name, "gender": gender, **extra}


def cast(pid: int, name: str, gender: int, order: int, credit: str) -> dict[str, object]:
    return person(pid, name, gender, character=f"role {pid}", order=order, credit_id=credit)


def crew(pid: int, name: str, gender: int, job: str, credit: str) -> dict[str, object]:
    return person(pid, name, gender, department="Directing", job=job, credit_id=credit)


def raw_credits() -> pd.DataFrame:
    toy_story_cast = [cast(31, "Tom Hanks", 2, 0, "c1"), cast(12898, "Tim Allen", 2, 1, "c2")]
    toy_story_crew = [crew(7879, "John Lasseter", 2, "Director", "w1")]
    jumanji_cast = [cast(2157, "Robin Williams", 0, 0, "c3"), cast(31, "Tom H.", 2, 1, "c4")]
    jumanji_crew = [crew(4945, "Joe Johnston", 2, "Director", "w2")]
    out_cast = [cast(1, "Nobody", 1, 0, "c9")]
    return pd.DataFrame(
        {
            "id": [862, 8844, 999, 862],
            "cast": [str(toy_story_cast), str(jumanji_cast), str(out_cast), str(toy_story_cast)],
            "crew": [str(toy_story_crew), str(jumanji_crew), "[]", str(toy_story_crew)],
        }
    )


def tables() -> dict[str, pd.DataFrame]:
    return {
        "raw_credits": raw_credits(),
        "movie_links": pd.DataFrame({"movie_id": [862, 8844]}),
        "movie_totals": pd.DataFrame({"movie_id": [862, 8844]}),
    }


# --- CreditsExtractor -------------------------------------------------------


def test_the_extractor_reads_the_credits_file(tmp_path: Path) -> None:
    (tmp_path / "credits.csv").write_text('cast,crew,id\n"[]","[]",862\n', encoding="utf-8")
    extractor = CreditsExtractor(tmp_path)

    raw = extractor.extract()["raw_credits"]

    assert extractor.source == "tmdb_credits"
    assert raw["id"].tolist() == [862]


# --- CreditsParser ----------------------------------------------------------


def rows() -> list[CreditsRow]:
    raw = raw_credits()
    return list(zip(raw["id"].tolist(), raw["cast"], raw["crew"], strict=True))


def test_parse_movie_adds_the_movie_id_to_each_person() -> None:
    movie_cast, movie_crew = CreditsParser.parse_movie(rows()[0])

    assert [p["movie_id"] for p in movie_cast] == [862, 862]
    assert movie_crew[0]["job"] == "Director"


def test_in_parallel_the_result_is_the_same_and_in_the_same_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sequential = CreditsParser.parse_all(rows(), workers=1)
    monkeypatch.setattr(CreditsParser, "PARALLEL_CUTOFF_MOVIES", 0)
    monkeypatch.setattr(CreditsParser, "CHUNK", 1)

    parallel = CreditsParser.parse_all(rows(), workers=2)

    assert parallel == sequential


@pytest.mark.parametrize(("total", "workers", "forked"), [(4, 2, 2), (10, 4, 7), (3, 4, 2)])
def test_the_pool_parses_all_but_one_worker_share(total: int, workers: int, forked: int) -> None:
    assert CreditsParser.forked_share(total, workers) == forked


# --- BuildCreditsTransformer ------------------------------------------------


@pytest.fixture
def built() -> dict[str, pd.DataFrame]:
    return dict(BuildCreditsTransformer().transform(tables(), CONTEXT))


def test_only_in_scope_movies_once_each(built: dict[str, pd.DataFrame]) -> None:
    assert sorted(set(built["cast_credits"]["movie_id"])) == [862, 8844]
    assert len(built["cast_credits"]) == 4


def test_on_a_tie_a_person_gets_the_first_name_in_order(built: dict[str, pd.DataFrame]) -> None:
    people = built["people"].set_index("person_id")

    assert people.loc[31, "name"] == "Tom H."
    assert people.loc[31, "gender"] == Gender.MALE


def test_an_unknown_gender_is_null_not_zero(built: dict[str, pd.DataFrame]) -> None:
    people = built["people"].set_index("person_id")

    assert people["gender"].isna().loc[2157]


def test_cast_and_crew_keep_only_their_columns(built: dict[str, pd.DataFrame]) -> None:
    assert list(built["cast_credits"].columns) == [
        "credit_id",
        "movie_id",
        "person_id",
        "character",
        "order",
    ]
    assert list(built["crew_credits"].columns) == [
        "credit_id",
        "movie_id",
        "person_id",
        "department",
        "job",
    ]


# --- EmbedCreditsSubsetTransformer ------------------------------------------


def test_each_movie_gets_its_main_cast_and_directors(built: dict[str, pd.DataFrame]) -> None:
    movies = pd.DataFrame({"movie_id": [862, 8844, 5]})

    embedded = EmbedCreditsSubsetTransformer().transform({**built, "movies": movies}, CONTEXT)
    toy_story, jumanji, unknown = embedded["movies"].to_dict("records")

    assert [p["name"] for p in toy_story["main_cast"]] == ["Tom Hanks", "Tim Allen"]
    assert toy_story["directors"] == [{"person_id": 7879, "name": "John Lasseter"}]
    assert jumanji["main_cast"][0]["order"] == 0
    assert unknown["main_cast"] == []
    assert unknown["directors"] == []


def test_the_main_cast_is_capped() -> None:
    size = CreditRules.MAIN_CAST_SIZE
    named_cast = pd.DataFrame(
        {
            "movie_id": [1] * (size + 5),
            "person_id": range(size + 5),
            "name": [f"p{i}" for i in range(size + 5)],
            "character": ["x"] * (size + 5),
            "order": range(size + 5),
        }
    )
    tables = {
        "named_cast": named_cast,
        "named_crew": pd.DataFrame(columns=["movie_id", "person_id", "name", "job"]),
        "movies": pd.DataFrame({"movie_id": [1]}),
    }

    movie = EmbedCreditsSubsetTransformer().transform(tables, CONTEXT)["movies"].iloc[0]

    assert len(movie["main_cast"]) == size
    assert movie["main_cast"][-1]["order"] == size - 1


def test_known_genders_are_female_and_male() -> None:
    assert Gender.known() == (Gender.FEMALE, Gender.MALE)


def test_movies_without_cast_or_crew_give_empty_tables() -> None:
    empty = {
        "raw_credits": pd.DataFrame({"cast": ["[]"], "crew": ["[]"], "id": [862]}),
        "movie_links": pd.DataFrame({"movie_id": [862]}),
        "movie_totals": pd.DataFrame({"movie_id": [862]}),
    }

    built = BuildCreditsTransformer().transform(empty, CONTEXT)

    assert built["cast_credits"].empty
    assert built["crew_credits"].empty
    assert built["people"].empty
