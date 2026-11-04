from __future__ import annotations

import pandas as pd

from reldoc.credits.enums.CreditType import CreditType
from reldoc.credits.enums.Gender import Gender
from reldoc.credits.mongo.CreditsCollection import CreditsCollection
from reldoc.credits.mongo.PeopleCollection import PeopleCollection

PEOPLE = pd.DataFrame(
    {
        "person_id": [31, 2157],
        "name": ["Tom Hanks", "Robin Williams"],
        "gender": pd.array([2, None], dtype="Int64"),
    }
)
CREDITS = {
    "cast_credits": pd.DataFrame(
        {
            "credit_id": ["c1"],
            "movie_id": [862],
            "person_id": [31],
            "character": ["Woody"],
            "order": [0],
        }
    ),
    "crew_credits": pd.DataFrame(
        {
            "credit_id": ["w1"],
            "movie_id": [862],
            "person_id": [7879],
            "department": ["Directing"],
            "job": ["Director"],
        }
    ),
}


def test_people_have_their_id_and_leave_out_an_unknown_gender() -> None:
    tom, robin = PeopleCollection.plan({"people": PEOPLE}).rows

    assert tom == {"_id": 31, "name": "Tom Hanks", "gender": 2}
    assert robin == {"_id": 2157, "name": "Robin Williams"}


def test_the_people_schema_only_accepts_known_genders() -> None:
    allowed = PeopleCollection.SCHEMA["properties"]["gender"]["enum"]

    assert allowed == [Gender.FEMALE.value, Gender.MALE.value]


def test_cast_and_crew_share_one_collection_told_apart_by_type() -> None:
    cast, crew = CreditsCollection.plan(CREDITS).rows

    assert cast["_id"] == "c1"
    assert cast["type"] == CreditType.CAST
    assert cast["character"] == "Woody"
    assert crew["type"] == CreditType.CREW
    assert "credit_id" not in crew


def test_credit_documents_only_use_schema_fields() -> None:
    declared = set(CreditsCollection.SCHEMA["properties"])

    for document in CreditsCollection.plan(CREDITS).rows:
        assert set(document) <= declared


def test_the_schema_accepts_exactly_the_credit_types() -> None:
    assert CreditsCollection.SCHEMA["properties"]["type"]["enum"] == ["cast", "crew"]
