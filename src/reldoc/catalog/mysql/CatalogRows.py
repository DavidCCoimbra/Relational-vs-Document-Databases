from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.framework.etl.steps.DriverRows import DriverRows

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet

type Row = dict[str, Any]


class CatalogRows:
    NESTED: ClassVar[tuple[str, ...]] = (
        "collection",
        "genres",
        "companies",
        "keywords",
        "main_cast",
        "directors",
    )

    @classmethod
    def plans(
        cls, tables: TableSet
    ) -> tuple[list[TablePlanDto], list[TablePlanDto], list[TablePlanDto]]:
        rows = DriverRows.of(tables["movies"])

        return cls._dictionaries(rows), [cls._movies(rows)], cls._link_tables(rows)

    @classmethod
    def _dictionaries(cls, rows: list[Row]) -> list[TablePlanDto]:
        collections = [row["collection"] for row in rows if row["collection"] is not None]

        return [
            TablePlanDto("collections", cls._unique(collections, "collection_id")),
            TablePlanDto("genres", cls._unique(cls._flat(rows, "genres"), "genre_id")),
            TablePlanDto("companies", cls._unique(cls._flat(rows, "companies"), "company_id")),
            TablePlanDto("keywords", cls._unique(cls._flat(rows, "keywords"), "keyword_id")),
        ]

    @classmethod
    def _movies(cls, rows: list[Row]) -> TablePlanDto:
        return TablePlanDto(
            "movies",
            [
                {
                    **{key: value for key, value in row.items() if key not in cls.NESTED},
                    "collection_id": row["collection"]["id"] if row["collection"] else None,
                }
                for row in rows
            ],
        )

    @classmethod
    def _link_tables(cls, rows: list[Row]) -> list[TablePlanDto]:
        return [
            TablePlanDto("movie_genres", cls._links(rows, "genres", "genre_id")),
            TablePlanDto("movie_companies", cls._links(rows, "companies", "company_id")),
            TablePlanDto("movie_keywords", cls._links(rows, "keywords", "keyword_id")),
        ]

    @staticmethod
    def _flat(rows: list[Row], column: str) -> list[Row]:
        return [item for row in rows for item in row[column]]

    @staticmethod
    def _links(rows: list[Row], column: str, key: str) -> list[Row]:
        return [
            {"movie_id": row["movie_id"], key: item["id"]} for row in rows for item in row[column]
        ]

    @staticmethod
    def _unique(items: list[Row], key: str) -> list[Row]:
        by_id = {item["id"]: item["name"] for item in items}
        return [{key: item_id, "name": by_id[item_id]} for item_id in sorted(by_id)]
