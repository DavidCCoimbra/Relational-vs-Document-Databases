from __future__ import annotations

from typing import ClassVar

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

from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection


class CatalogTables:
    @staticmethod
    def _dictionary(name: str, key: str, length: int, *, unique_name: bool = False) -> Table:
        return Table(
            name,
            MySQLConnection.metadata,
            Column(key, Integer, primary_key=True, autoincrement=False),
            Column("name", String(length), nullable=False, unique=unique_name),
        )

    @staticmethod
    def _link(name: str, key: str, parent: str) -> Table:
        return Table(
            name,
            MySQLConnection.metadata,
            Column(
                "movie_id", ForeignKey("movies.movie_id", ondelete="RESTRICT"), primary_key=True
            ),
            Column(key, ForeignKey(f"{parent}.{key}", ondelete="RESTRICT"), primary_key=True),
        )

    collections: ClassVar[Table] = _dictionary("collections", "collection_id", 255)
    genres: ClassVar[Table] = _dictionary("genres", "genre_id", 64, unique_name=True)
    companies: ClassVar[Table] = _dictionary("companies", "company_id", 255)
    keywords: ClassVar[Table] = _dictionary("keywords", "keyword_id", 255)

    movies: ClassVar[Table] = Table(
        "movies",
        MySQLConnection.metadata,
        Column("movie_id", Integer, primary_key=True, autoincrement=False),
        Column("movielens_id", Integer, unique=True),
        Column("imdb_id", String(16), unique=True),
        Column("collection_id", ForeignKey("collections.collection_id", ondelete="RESTRICT")),
        Column("title", String(255), nullable=False),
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

    movie_genres: ClassVar[Table] = _link("movie_genres", "genre_id", "genres")
    movie_companies: ClassVar[Table] = _link("movie_companies", "company_id", "companies")
    movie_keywords: ClassVar[Table] = _link("movie_keywords", "keyword_id", "keywords")
