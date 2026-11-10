from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, ClassVar

from sqlalchemy import TextClause, text

from reldoc.credits.CreditRules import CreditRules
from reldoc.ratings.mysql.GeographicPoint import GeographicPoint
from reldoc.workload.improvements.StoredAverageSchema import StoredAverageSchema
from reldoc.workload.model.queries.enums.MovieSort import MovieSort
from reldoc.workload.mysql.dtos.SqlStatementDto import SqlStatementDto

if TYPE_CHECKING:
    from reldoc.workload.model.GeoPoint import GeoPoint
    from reldoc.workload.model.queries.abstracts.NearbyQueryBase import NearbyQueryBase
    from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
    from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
    from reldoc.workload.model.queries.NearbyPairsQuery import NearbyPairsQuery

_DIRECTOR = CreditRules.DIRECTOR_JOB
_POINT = f"ST_GeomFromText(:{{}}, {GeographicPoint.SRID}, '{GeographicPoint.AXIS_ORDER}')"
_MAIN_CAST = CreditRules.MAIN_CAST_SIZE


class MySQLQueries:
    _SUMMARY: ClassVar[str] = (
        "m.movie_id, m.title, m.release_date, m.original_language, m.rating_count, m.rating_sum"
    )
    _FROM_MOVIES: ClassVar[str] = "FROM movies m"
    _GENRE_JOINS: ClassVar[str] = (
        "JOIN movie_genres mg ON mg.movie_id = m.movie_id JOIN genres g ON g.genre_id = mg.genre_id"
    )
    _COMPUTED_AVERAGE: ClassVar[str] = "CAST(m.rating_sum AS DOUBLE) / m.rating_count"
    _STORED_AVERAGE: ClassVar[str] = f"m.{StoredAverageSchema.FIELD}"
    # Left alone, the optimizer starts from the genre and sorts, never using the index. Starting
    # from `movies` reads the best movies first and stops at the limit: right for common genres,
    # many more rows read for a rare one. With a year or a language too, the optimizer chooses.
    _FROM_AVERAGE_INDEX: ClassVar[str] = (
        f"FROM movies m FORCE INDEX ({StoredAverageSchema.MYSQL_INDEX})"
    )
    _SELECT_FROM_AVERAGE_INDEX: ClassVar[str] = "SELECT STRAIGHT_JOIN"

    RATINGS_PER_YEAR: ClassVar[TextClause] = text(
        "SELECT YEAR(rated_at) AS year, COUNT(*) AS total, SUM(rating) AS rating_sum"
        " FROM ratings GROUP BY YEAR(rated_at) ORDER BY year"
    )
    USER_TOTALS: ClassVar[TextClause] = text(
        "SELECT rating_count, rating_sum FROM users WHERE user_id = :user_id"
    )
    FAVORITE_GENRES: ClassVar[TextClause] = text(
        "SELECT g.name FROM ratings r"
        " JOIN movie_genres mg ON mg.movie_id = r.movie_id"
        " JOIN genres g ON g.genre_id = mg.genre_id"
        " WHERE r.user_id = :user_id"
        " GROUP BY g.genre_id, g.name ORDER BY COUNT(*) DESC, g.name LIMIT :top"
    )
    MOVIE: ClassVar[TextClause] = text(
        "SELECT title, overview, release_date, poster_path, rating_count, rating_sum"
        " FROM movies WHERE movie_id = :movie_id"
    )
    MOVIE_GENRES: ClassVar[TextClause] = text(
        "SELECT g.name FROM movie_genres mg JOIN genres g ON g.genre_id = mg.genre_id"
        " WHERE mg.movie_id = :movie_id ORDER BY g.genre_id"
    )
    MAIN_CAST: ClassVar[TextClause] = text(
        "SELECT p.person_id, p.name, c.character_name, c.cast_order FROM cast_credits c"  # noqa: S608 - fixed constants, no input
        " JOIN people p ON p.person_id = c.person_id WHERE c.movie_id = :movie_id"
        f" ORDER BY c.cast_order, c.person_id, c.character_name LIMIT {_MAIN_CAST}"
    )
    DIRECTORS: ClassVar[TextClause] = text(
        "SELECT p.person_id, p.name FROM crew_credits c"  # noqa: S608 - fixed constants, no input
        " JOIN people p ON p.person_id = c.person_id"
        f" WHERE c.movie_id = :movie_id AND c.job = '{_DIRECTOR}' ORDER BY p.person_id"
    )
    MOVIE_PAGE: ClassVar[TextClause] = text(
        "SELECT m.title, m.overview, m.release_date, m.poster_path, m.rating_count, m.rating_sum,"  # noqa: S608 - fixed constants, no input
        " (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', g.genre_id, 'name', g.name))"
        "  FROM movie_genres mg JOIN genres g ON g.genre_id = mg.genre_id"
        "  WHERE mg.movie_id = :movie_id) AS genres,"
        " (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', top.person_id, 'name', top.name,"
        "   'character', top.character_name, 'order', top.cast_order))"
        "  FROM (SELECT p.person_id, p.name, c.character_name, c.cast_order FROM cast_credits c"
        "   JOIN people p ON p.person_id = c.person_id WHERE c.movie_id = :movie_id"
        f"   ORDER BY c.cast_order, c.person_id, c.character_name LIMIT {_MAIN_CAST})"
        "  AS top) AS main_cast,"
        " (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', p.person_id, 'name', p.name))"
        "  FROM crew_credits c JOIN people p ON p.person_id = c.person_id"
        f"  WHERE c.movie_id = :movie_id AND c.job = '{_DIRECTOR}') AS directors"
        " FROM movies m WHERE m.movie_id = :movie_id"
    )
    USER_HISTORY: ClassVar[TextClause] = text(
        "SELECT r.movie_id, m.title, r.rating, r.rated_at FROM ratings r"
        " JOIN movies m ON m.movie_id = r.movie_id WHERE r.user_id = :user_id"
        " ORDER BY r.rated_at DESC, r.movie_id LIMIT :limit"
    )
    # The buffer is a polygon inside the circle, so it is drawn 2% wider: it only lets the spatial
    # index skip the far users, and the exact distance on the sphere decides.
    NEARBY_GENRES: ClassVar[TextClause] = text(
        "SELECT g.name AS genre, COUNT(*) AS total, SUM(r.rating) AS rating_sum,"  # noqa: S608 - fixed constants, no input
        " COUNT(DISTINCT r.user_id) AS users"
        " FROM users u"
        " JOIN ratings r ON r.user_id = u.user_id"
        " JOIN movie_genres mg ON mg.movie_id = r.movie_id"
        " JOIN genres g ON g.genre_id = mg.genre_id"
        f" WHERE ST_Within(u.location, ST_Buffer({_POINT.format('center')}, :search_m))"
        f" AND ST_Distance_Sphere(u.location, {_POINT.format('center')}) <= :radius_m"
        " GROUP BY g.genre_id, g.name HAVING COUNT(*) >= :min_ratings"
        " ORDER BY CAST(SUM(r.rating) AS DOUBLE) / COUNT(*) DESC, g.name"
    )
    NEARBY_PAIRS: ClassVar[TextClause] = text(
        "SELECT d.person_id AS director_id, d.name AS director,"  # noqa: S608 - fixed constants, no input
        " a.person_id AS actor_id, a.name AS actor, g.name AS genre,"
        " COUNT(*) AS total, SUM(r.rating) AS rating_sum, COUNT(DISTINCT r.user_id) AS users"
        " FROM users u"
        " JOIN ratings r ON r.user_id = u.user_id"
        " JOIN movie_genres mg ON mg.movie_id = r.movie_id"
        " JOIN genres g ON g.genre_id = mg.genre_id"
        f" JOIN crew_credits cc ON cc.movie_id = r.movie_id AND cc.job = '{_DIRECTOR}'"
        " JOIN people d ON d.person_id = cc.person_id"
        " JOIN cast_credits ca ON ca.movie_id = r.movie_id AND ca.cast_order = 0"
        " JOIN people a ON a.person_id = ca.person_id"
        f" WHERE ST_Within(u.location, ST_Buffer({_POINT.format('center')}, :search_m))"
        f" AND ST_Distance_Sphere(u.location, {_POINT.format('center')}) <= :radius_m"
        " GROUP BY d.person_id, d.name, a.person_id, a.name, g.genre_id, g.name"
        " HAVING COUNT(*) >= :min_ratings"
        " ORDER BY CAST(SUM(r.rating) AS DOUBLE) / COUNT(*) DESC, COUNT(*) DESC,"
        " d.person_id, a.person_id, g.name LIMIT :limit"
    )
    NEARBY_SEARCH_MARGIN: ClassVar[float] = 1.02
    FILMOGRAPHY: ClassVar[TextClause] = text(
        "SELECT m.movie_id, m.title, credit.label, m.rating_count, m.rating_sum FROM ("
        " SELECT movie_id, character_name AS label FROM cast_credits WHERE person_id = :person"
        " UNION ALL"
        " SELECT movie_id, job AS label FROM crew_credits WHERE person_id = :person"
        ") AS credit JOIN movies m ON m.movie_id = credit.movie_id"
        " ORDER BY m.movie_id, credit.label"
    )

    ADJUST_MOVIE_TOTALS: ClassVar[TextClause] = text(
        "UPDATE movies SET rating_count = rating_count + :count, rating_sum = rating_sum + :delta"
        " WHERE movie_id = :movie_id"
    )
    ADJUST_USER_TOTALS: ClassVar[TextClause] = text(
        "UPDATE users SET rating_count = rating_count + :count, rating_sum = rating_sum + :delta"
        " WHERE user_id = :user_id"
    )
    ADD_USER: ClassVar[TextClause] = text(
        "INSERT INTO users (user_id, rating_count, rating_sum, location)"  # noqa: S608 - fixed constants, no input
        f" VALUES (:id, 0, 0, {_POINT.format('location')})"
    )
    INSERT_RATING: ClassVar[TextClause] = text(
        "INSERT INTO ratings (user_id, movie_id, rating, rated_at)"
        " VALUES (:user_id, :movie_id, :rating, :rated_at)"
    )
    LOCK_RATING: ClassVar[TextClause] = text(
        "SELECT rating FROM ratings WHERE user_id = :user_id AND movie_id = :movie_id FOR UPDATE"
    )
    UPDATE_RATING: ClassVar[TextClause] = text(
        "UPDATE ratings SET rating = :rating WHERE user_id = :user_id AND movie_id = :movie_id"
    )
    DELETE_RATING: ClassVar[TextClause] = text(
        "DELETE FROM ratings WHERE user_id = :user_id AND movie_id = :movie_id"
    )
    SUBTRACT_USER_RATINGS_FROM_MOVIES: ClassVar[TextClause] = text(
        "UPDATE movies m JOIN ratings r ON r.movie_id = m.movie_id"
        " SET m.rating_count = m.rating_count - 1,"
        " m.rating_sum = m.rating_sum - r.rating"
        " WHERE r.user_id = :user_id"
    )
    DELETE_USER: ClassVar[TextClause] = text("DELETE FROM users WHERE user_id = :user_id")
    INSERT_MOVIE: ClassVar[TextClause] = text(
        "INSERT INTO movies"
        " (movie_id, title, original_language, release_date, rating_count, rating_sum)"
        " VALUES (:movie_id, :title, :language, :released, 0, 0)"
    )
    INSERT_GENRE: ClassVar[TextClause] = text(
        "INSERT IGNORE INTO genres (genre_id, name) VALUES (:id, :name)"
    )
    INSERT_MOVIE_GENRE: ClassVar[TextClause] = text(
        "INSERT INTO movie_genres (movie_id, genre_id) VALUES (:m, :g)"
    )
    INSERT_CAST_CREDIT: ClassVar[TextClause] = text(
        "INSERT INTO cast_credits (credit_id, movie_id, person_id, character_name, cast_order)"
        " VALUES (:credit_id, :movie_id, :person_id, :character, :order)"
    )

    @classmethod
    def nearby_genres(cls, query: NearbyGenresQuery) -> SqlStatementDto:
        return SqlStatementDto(cls.NEARBY_GENRES, cls._nearby_params(query))

    @classmethod
    def nearby_pairs(cls, query: NearbyPairsQuery) -> SqlStatementDto:
        params = cls._nearby_params(query) | {"limit": query.limit}
        return SqlStatementDto(cls.NEARBY_PAIRS, params)

    @staticmethod
    def location(point: GeoPoint) -> str:
        return GeographicPoint.wkt((point.longitude, point.latitude))

    @classmethod
    def search_movies(cls, search: MovieSearchQuery, *, stored_average: bool) -> SqlStatementDto:
        joins, where, params = cls._search_filters(search)
        if search.sort is MovieSort.AVERAGE_RATING:
            only_genre = search.year is None and search.language is None
            sql = cls._ranked_by_average(
                where, stored_average=stored_average, joins=joins, force_average_index=only_genre
            )
        else:
            sql = (
                f"SELECT {cls._SUMMARY} {cls._FROM_MOVIES} {joins} {cls._where(where)}"
                " ORDER BY m.release_date DESC, m.movie_id LIMIT :limit"
            )
        return SqlStatementDto(text(sql), params)

    @classmethod
    def top_movies_by_genre(
        cls, genre: str, *, min_ratings: int, limit: int, stored_average: bool
    ) -> SqlStatementDto:
        sql = cls._ranked_by_average(
            ["g.name = :genre", "m.rating_count >= :min_ratings"],
            stored_average=stored_average,
            joins=cls._GENRE_JOINS,
        )
        params = {"genre": genre, "min_ratings": min_ratings, "limit": limit}
        return SqlStatementDto(text(sql), params)

    @classmethod
    def _nearby_params(cls, query: NearbyQueryBase) -> dict[str, Any]:
        return {
            "center": cls.location(query.center),
            "radius_m": query.radius_m,
            "search_m": query.radius_m * cls.NEARBY_SEARCH_MARGIN,
            "min_ratings": query.min_ratings,
        }

    @classmethod
    def _search_filters(cls, search: MovieSearchQuery) -> tuple[str, list[str], dict[str, Any]]:
        where: list[str] = []
        params: dict[str, Any] = {"limit": search.limit}
        joins = ""
        if search.genre is not None:
            joins = cls._GENRE_JOINS
            where.append("g.name = :genre")
            params["genre"] = search.genre
        if search.year is not None:
            where.append("m.release_date >= :year_start AND m.release_date <= :year_end")
            params["year_start"] = date(search.year, 1, 1)
            params["year_end"] = date(search.year, 12, 31)
        if search.language is not None:
            where.append("m.original_language = :language")
            params["language"] = search.language
        return joins, where, params

    @classmethod
    def _ranked_by_average(
        cls,
        where: list[str],
        *,
        stored_average: bool,
        joins: str,
        force_average_index: bool = True,
    ) -> str:
        condition = cls._where(where)
        match (stored_average, force_average_index):
            case (True, False):
                return (
                    f"SELECT {cls._SUMMARY} {cls._FROM_MOVIES} {joins} {condition}"
                    f" ORDER BY {cls._STORED_AVERAGE} DESC, m.movie_id LIMIT :limit"
                )
            case (True, True):
                return (
                    f"{cls._SELECT_FROM_AVERAGE_INDEX} {cls._SUMMARY} {cls._FROM_AVERAGE_INDEX}"
                    f" {joins} {condition}"
                    f" ORDER BY {cls._STORED_AVERAGE} DESC, m.movie_id LIMIT :limit"
                )
            case _:
                return (
                    f"SELECT {cls._SUMMARY} {cls._FROM_MOVIES} {joins} {condition}"
                    f" ORDER BY {cls._COMPUTED_AVERAGE} DESC, m.movie_id LIMIT :limit"
                )

    @staticmethod
    def _where(conditions: list[str]) -> str:
        return f"WHERE {' AND '.join(conditions)}" if conditions else ""
