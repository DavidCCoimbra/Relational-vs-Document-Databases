"""Every statement MySQL runs, named after the workload (ADR 0019). No logic, only SQL."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from sqlalchemy import text

from bda.workload.model import MovieSort

if TYPE_CHECKING:
    from sqlalchemy.sql.elements import TextClause

    from bda.workload.model import MovieSearch

_SUMMARY = "m.movie_id, m.title, m.release_date, m.original_language, m.rating_count, m.rating_sum"
_FROM_MOVIES = "FROM movies m"
_GENRE_JOINS = (
    "JOIN movie_genres mg ON mg.movie_id = m.movie_id JOIN genres g ON g.genre_id = mg.genre_id"
)
_COMPUTED_AVERAGE = "CAST(m.rating_sum AS DOUBLE) / m.rating_count"
_STORED_AVERAGE = "m.average_rating"

# Left alone, the optimizer starts from the genre and sorts, never using the index. Starting from
# `movies` reads the best movies first and stops at the limit. It suits common genres, and would
# read many more rows for a rare one (ADR 0021).
_FROM_AVERAGE_INDEX = "FROM movies m FORCE INDEX (imp_movies_average)"
_SELECT_FROM_AVERAGE_INDEX = "SELECT STRAIGHT_JOIN"


@dataclass(frozen=True, slots=True)
class Statement:
    sql: TextClause
    params: dict[str, Any] = field(default_factory=dict)


def _ranked_by_average(where: list[str], *, stored_average: bool, joins: str) -> str:
    condition = f"WHERE {' AND '.join(where)}" if where else ""
    if stored_average:
        return (
            f"{_SELECT_FROM_AVERAGE_INDEX} {_SUMMARY} {_FROM_AVERAGE_INDEX} {joins} {condition}"
            f" ORDER BY {_STORED_AVERAGE} DESC, m.movie_id LIMIT :limit"
        )
    return (
        f"SELECT {_SUMMARY} {_FROM_MOVIES} {joins} {condition}"
        f" ORDER BY {_COMPUTED_AVERAGE} DESC, m.movie_id LIMIT :limit"
    )


def search_movies(search: MovieSearch, *, stored_average: bool) -> Statement:
    """R1 and R2: optional filters, by date or by average."""
    where: list[str] = []
    params: dict[str, Any] = {"limit": search.limit}
    joins = ""
    if search.genre is not None:
        joins = _GENRE_JOINS
        where.append("g.name = :genre")
        params["genre"] = search.genre
    if search.year is not None:
        where.append("m.release_date >= :year_start AND m.release_date <= :year_end")
        params["year_start"] = f"{search.year}-01-01"
        params["year_end"] = f"{search.year}-12-31"
    if search.language is not None:
        where.append("m.original_language = :language")
        params["language"] = search.language
    if search.sort is MovieSort.AVERAGE_RATING:
        sql = _ranked_by_average(where, stored_average=stored_average, joins=joins)
    else:
        condition = f"WHERE {' AND '.join(where)}" if where else ""
        sql = (
            f"SELECT {_SUMMARY} {_FROM_MOVIES} {joins} {condition}"
            " ORDER BY m.release_date DESC, m.movie_id LIMIT :limit"
        )
    return Statement(text(sql), params)


def top_movies_by_genre(
    genre: str, *, min_ratings: int, limit: int, stored_average: bool
) -> Statement:
    """R3: the best movies of a genre, with a minimum number of ratings."""
    sql = _ranked_by_average(
        ["g.name = :genre", "m.rating_count >= :min_ratings"],
        stored_average=stored_average,
        joins=_GENRE_JOINS,
    )
    return Statement(text(sql), {"genre": genre, "min_ratings": min_ratings, "limit": limit})


# R4
RATINGS_PER_YEAR = text(
    "SELECT YEAR(rated_at) AS year, COUNT(*) AS total, SUM(rating) AS rating_sum"
    " FROM ratings GROUP BY YEAR(rated_at) ORDER BY year"
)

# R5
USER_TOTALS = text("SELECT rating_count, rating_sum FROM users WHERE user_id = :user_id")
FAVORITE_GENRES = text(
    "SELECT g.name FROM ratings r"
    " JOIN movie_genres mg ON mg.movie_id = r.movie_id"
    " JOIN genres g ON g.genre_id = mg.genre_id"
    " WHERE r.user_id = :user_id"
    " GROUP BY g.genre_id, g.name ORDER BY COUNT(*) DESC, g.name LIMIT :top"
)

# R6, in four queries
MOVIE = text(
    "SELECT title, overview, release_date, poster_path, rating_count, rating_sum"
    " FROM movies WHERE movie_id = :movie_id"
)
MOVIE_GENRES = text(
    "SELECT g.name FROM movie_genres mg JOIN genres g ON g.genre_id = mg.genre_id"
    " WHERE mg.movie_id = :movie_id ORDER BY g.genre_id"
)
MAIN_CAST = text(
    "SELECT p.person_id, p.name, c.character_name, c.cast_order FROM cast_credits c"
    " JOIN people p ON p.person_id = c.person_id WHERE c.movie_id = :movie_id"
    " ORDER BY c.cast_order, c.person_id, c.character_name LIMIT 10"
)
DIRECTORS = text(
    "SELECT p.person_id, p.name FROM crew_credits c"
    " JOIN people p ON p.person_id = c.person_id"
    " WHERE c.movie_id = :movie_id AND c.job = 'Director' ORDER BY p.person_id"
)

# R6, in one query (ADR 0021)
MOVIE_PAGE = text(
    "SELECT m.title, m.overview, m.release_date, m.poster_path, m.rating_count, m.rating_sum,"
    " (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', g.genre_id, 'name', g.name))"
    "  FROM movie_genres mg JOIN genres g ON g.genre_id = mg.genre_id"
    "  WHERE mg.movie_id = :movie_id) AS genres,"
    " (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', top.person_id, 'name', top.name,"
    "   'character', top.character_name, 'order', top.cast_order))"
    "  FROM (SELECT p.person_id, p.name, c.character_name, c.cast_order FROM cast_credits c"
    "   JOIN people p ON p.person_id = c.person_id WHERE c.movie_id = :movie_id"
    "   ORDER BY c.cast_order, c.person_id, c.character_name LIMIT 10) AS top) AS main_cast,"
    " (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', p.person_id, 'name', p.name))"
    "  FROM crew_credits c JOIN people p ON p.person_id = c.person_id"
    "  WHERE c.movie_id = :movie_id AND c.job = 'Director') AS directors"
    " FROM movies m WHERE m.movie_id = :movie_id"
)

# R7
USER_HISTORY = text(
    "SELECT r.movie_id, m.title, r.rating, r.rated_at FROM ratings r"
    " JOIN movies m ON m.movie_id = r.movie_id WHERE r.user_id = :user_id"
    " ORDER BY r.rated_at DESC, r.movie_id LIMIT :limit"
)

# R8
FILMOGRAPHY = text(
    "SELECT m.movie_id, m.title, credit.label, m.rating_count, m.rating_sum FROM ("
    " SELECT movie_id, character_name AS label FROM cast_credits WHERE person_id = :person"
    " UNION ALL"
    " SELECT movie_id, job AS label FROM crew_credits WHERE person_id = :person"
    ") AS credit JOIN movies m ON m.movie_id = credit.movie_id"
    " ORDER BY m.movie_id, credit.label"
)

# Totals, used by W1, W2 and W3
ADJUST_MOVIE_TOTALS = text(
    "UPDATE movies SET rating_count = rating_count + :count, rating_sum = rating_sum + :delta"
    " WHERE movie_id = :movie_id"
)
ADJUST_USER_TOTALS = text(
    "UPDATE users SET rating_count = rating_count + :count, rating_sum = rating_sum + :delta"
    " WHERE user_id = :user_id"
)

# W1
ADD_USER = text("INSERT INTO users (user_id, rating_count, rating_sum) VALUES (:id, 0, 0)")
INSERT_RATING = text(
    "INSERT INTO ratings (user_id, movie_id, rating, rated_at)"
    " VALUES (:user_id, :movie_id, :rating, :rated_at)"
)

# W2 and W3
LOCK_RATING = text(
    "SELECT rating FROM ratings WHERE user_id = :user_id AND movie_id = :movie_id FOR UPDATE"
)
UPDATE_RATING = text(
    "UPDATE ratings SET rating = :rating WHERE user_id = :user_id AND movie_id = :movie_id"
)
DELETE_RATING = text("DELETE FROM ratings WHERE user_id = :user_id AND movie_id = :movie_id")
SUBTRACT_USER_RATINGS_FROM_MOVIES = text(
    "UPDATE movies m JOIN ratings r ON r.movie_id = m.movie_id"
    " SET m.rating_count = m.rating_count - 1,"
    " m.rating_sum = m.rating_sum - r.rating"
    " WHERE r.user_id = :user_id"
)
DELETE_USER = text("DELETE FROM users WHERE user_id = :user_id")

# W4
INSERT_MOVIE = text(
    "INSERT INTO movies"
    " (movie_id, title, original_language, release_date, rating_count, rating_sum)"
    " VALUES (:movie_id, :title, :language, :released, 0, 0)"
)
INSERT_GENRE = text("INSERT IGNORE INTO genres (genre_id, name) VALUES (:id, :name)")
INSERT_MOVIE_GENRE = text("INSERT INTO movie_genres (movie_id, genre_id) VALUES (:m, :g)")
INSERT_CAST_CREDIT = text(
    "INSERT INTO cast_credits (credit_id, movie_id, person_id, character_name, cast_order)"
    " VALUES (:credit_id, :movie_id, :person_id, :character, :order)"
)
