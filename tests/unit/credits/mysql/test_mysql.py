from __future__ import annotations

import pandas as pd

from reldoc.credits.mysql.CreditsRows import CreditsRows
from reldoc.credits.mysql.CreditsTables import CreditsTables
from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection


def test_the_three_tables_are_in_the_shared_metadata() -> None:
    for table in (CreditsTables.people, CreditsTables.cast_credits, CreditsTables.crew_credits):
        assert table is MySQLConnection.metadata.tables[table.name]


def test_credits_point_to_a_movie_and_a_person() -> None:
    for table in (CreditsTables.cast_credits, CreditsTables.crew_credits):
        targets = {fk.target_fullname for fk in table.foreign_keys}
        assert targets == {"movies.movie_id", "people.person_id"}


def test_reserved_words_are_renamed_for_mysql() -> None:
    cast = pd.DataFrame(
        {
            "credit_id": ["c1"],
            "movie_id": [862],
            "person_id": [31],
            "character": ["Woody"],
            "order": [0],
        }
    )
    crew = pd.DataFrame(
        {
            "credit_id": ["w1"],
            "movie_id": [862],
            "person_id": [7879],
            "department": ["Directing"],
            "job": ["Director"],
        }
    )

    cast_plan, crew_plan = CreditsRows.credits({"cast_credits": cast, "crew_credits": crew})

    assert cast_plan.rows == [
        {
            "credit_id": "c1",
            "movie_id": 862,
            "person_id": 31,
            "character_name": "Woody",
            "cast_order": 0,
        }
    ]
    assert set(cast_plan.rows[0]) <= {c.name for c in CreditsTables.cast_credits.columns}
    assert crew_plan.name == "crew_credits"


def test_people_rows() -> None:
    people = pd.DataFrame(
        {"person_id": [31], "name": ["Tom Hanks"], "gender": pd.array([2], dtype="Int64")}
    )

    assert CreditsRows.people({"people": people}).rows == [
        {"person_id": 31, "name": "Tom Hanks", "gender": 2}
    ]
