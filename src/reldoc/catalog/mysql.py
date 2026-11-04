"""Catalog tables in MySQL (ADR 0013) and their conversion from Parquet."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    Double,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Table,
    Text,
)

from bda.etl.batches import TablePlan
from bda.etl.steps import records
from bda.infrastructure.mysql import metadata

if TYPE_CHECKING:
    from bda.etl.contracts import TableSet


def _dictionary(name: str, key: str, length: int) -> Table:
    return Table(
        name,
        metadata,
        Column(key, Integer, primary_key=True, autoincrement=False),
        Column("name", String(length), nullable=False),
    )


def _link(name: str, key: str, parent: str) -> Table:
    return Table(
        name,
        metadata,
        Column("movie_id", ForeignKey("movies.movie_id", ondelete="RESTRICT"), primary_key=True),
        Column(key, ForeignKey(f"{parent}.{key}", ondelete="RESTRICT"), primary_key=True),
    )


collections = _dictionary("collections", "collection_id", 255)
genres = _dictionary("genres", "genre_id", 64)
companies = _dictionary("companies", "company_id", 255)
keywords = _dictionary("keywords", "keyword_id", 255)

movies = Table(
    "movies",
    metadata,
    Column("movie_id", Integer, primary_key=True, autoincrement=False),
    Column("movielens_id", Integer, unique=True),
    Column("imdb_id", String(16), unique=True),
    Column("collection_id", ForeignKey("collections.collection_id", ondelete="RESTRICT")),
    Column("title", String(255), nullable=False),
    # Metadata from the source (TMDB): every loaded movie has it, one created in the app does not.
    Column("original_title", String(255)),
    Column("original_language", String(8)),
    Column("release_date", Date),
    Column("status", String(32)),
    Column("runtime", Integer),
    Column("budget", BigInteger),
    Column("revenue", BigInteger),
    Column("overview", Text),
    Column("tagline", String(512)),
    Column("homepage", String(512)),
    Column("poster_path", String(64)),
    Column("adult", Boolean),
    Column("tmdb_vote_average", Double),
    Column("tmdb_vote_count", Integer),
    Column("tmdb_popularity", Double),
    Column("rating_count", Integer, nullable=False),
    Column("rating_sum", Numeric(12, 1), nullable=False),
    CheckConstraint("rating_count >= 0", name="movies_rating_count_positive"),
)

movie_genres = _link("movie_genres", "genre_id", "genres")
movie_companies = _link("movie_companies", "company_id", "companies")
movie_keywords = _link("movie_keywords", "keyword_id", "keywords")

_NESTED = ("collection", "genres", "companies", "keywords", "main_cast", "directors")


def _unique(rows: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    by_id = {item["id"]: item["name"] for item in rows}
    return [{key: item_id, "name": by_id[item_id]} for item_id in sorted(by_id)]


def catalog_plans(tables: TableSet) -> tuple[list[TablePlan], list[TablePlan], list[TablePlan]]:
    """Explodes the lists (ADR 0006). Returns dictionaries, movies and link tables."""
    rows = records(tables["movies"])

    def flat(column: str) -> list[dict[str, Any]]:
        return [item for row in rows for item in row[column]]

    found_collections = [row["collection"] for row in rows if row["collection"] is not None]
    dictionaries = [
        TablePlan("collections", _unique(found_collections, "collection_id")),
        TablePlan("genres", _unique(flat("genres"), "genre_id")),
        TablePlan("companies", _unique(flat("companies"), "company_id")),
        TablePlan("keywords", _unique(flat("keywords"), "keyword_id")),
    ]
    movie_rows = [
        {
            **{key: value for key, value in row.items() if key not in _NESTED},
            "collection_id": row["collection"]["id"] if row["collection"] else None,
        }
        for row in rows
    ]

    def links(column: str, key: str) -> list[dict[str, Any]]:
        return [
            {"movie_id": row["movie_id"], key: item["id"]} for row in rows for item in row[column]
        ]

    link_plans = [
        TablePlan("movie_genres", links("genres", "genre_id")),
        TablePlan("movie_companies", links("companies", "company_id")),
        TablePlan("movie_keywords", links("keywords", "keyword_id")),
    ]
    return dictionaries, [TablePlan("movies", movie_rows)], link_plans
