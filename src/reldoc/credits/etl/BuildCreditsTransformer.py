from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, override

import pandas as pd

from reldoc.credits.enums.Gender import Gender
from reldoc.credits.etl.CreditsParser import CreditsParser
from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    from reldoc.credits.etl.CreditsParser import CreditsRow
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto


class BuildCreditsTransformer(ITransformer):
    CAST_COLUMNS: ClassVar[list[str]] = [
        "credit_id",
        "movie_id",
        "id",
        "name",
        "gender",
        "character",
        "order",
    ]
    CREW_COLUMNS: ClassVar[list[str]] = [
        "credit_id",
        "movie_id",
        "id",
        "name",
        "gender",
        "department",
        "job",
    ]
    PERSON_RENAME: ClassVar[dict[str, str]] = {"id": "person_id"}

    @property
    @override
    def name(self) -> str:
        return "build_credits"

    @override
    def transform(self, tables: TableSet, context: RunContextDto) -> TableSet:
        raw = self._scoped_credits(tables)
        rows = list(zip(raw["id"].tolist(), raw["cast"], raw["crew"], strict=True))
        cast, crew = self._parsed(rows, context.workers)
        cast_df = pd.DataFrame(cast, columns=self.CAST_COLUMNS).rename(columns=self.PERSON_RENAME)
        crew_df = pd.DataFrame(crew, columns=self.CREW_COLUMNS).rename(columns=self.PERSON_RENAME)

        return {
            **tables,
            "people": self._people(cast_df, crew_df),
            "cast_credits": cast_df[
                ["credit_id", "movie_id", "person_id", "character", "order"]
            ].sort_values("credit_id", ignore_index=True),
            "crew_credits": crew_df[
                ["credit_id", "movie_id", "person_id", "department", "job"]
            ].sort_values("credit_id", ignore_index=True),
            "named_cast": cast_df[["movie_id", "person_id", "name", "character", "order"]],
            "named_crew": crew_df[["movie_id", "person_id", "name", "job"]],
        }

    @staticmethod
    def _scoped_credits(tables: TableSet) -> pd.DataFrame:
        scope = set(tables["movie_links"]["movie_id"]) & set(tables["movie_totals"]["movie_id"])
        raw = tables["raw_credits"].drop_duplicates("id")
        return raw[raw["id"].isin(scope)]

    @staticmethod
    def _parsed(
        rows: list[CreditsRow], workers: int
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        cast: list[dict[str, Any]] = []
        crew: list[dict[str, Any]] = []
        for movie_cast, movie_crew in CreditsParser.parse_all(rows, workers):
            cast.extend(movie_cast)
            crew.extend(movie_crew)
        return cast, crew

    @classmethod
    def _people(cls, cast: pd.DataFrame, crew: pd.DataFrame) -> pd.DataFrame:
        everyone = pd.concat(
            [cast[["person_id", "name", "gender"]], crew[["person_id", "name", "gender"]]]
        )

        known = everyone[everyone["gender"] != Gender.UNKNOWN]

        names = cls._most_frequent(everyone, "name")
        genders = cls._most_frequent(known, "gender")

        people = names.to_frame().join(genders).reset_index()
        people["gender"] = people["gender"].astype("Int64")

        return people

    @staticmethod
    def _most_frequent(rows: pd.DataFrame, column: str) -> pd.Series[Any]:
        counts = rows.groupby(["person_id", column]).size().reset_index(name="frequency")

        ranked = counts.sort_values(
            ["person_id", "frequency", column], ascending=[True, False, True]
        )

        return ranked.drop_duplicates("person_id").set_index("person_id")[column]
