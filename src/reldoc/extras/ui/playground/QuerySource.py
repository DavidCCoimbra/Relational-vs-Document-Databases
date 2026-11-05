from __future__ import annotations

import inspect
from typing import ClassVar

from reldoc.workload.mongo.MongoMovieReader import MongoMovieReader
from reldoc.workload.mongo.MongoMovieWriter import MongoMovieWriter
from reldoc.workload.mysql.MySQLMovieReader import MySQLMovieReader
from reldoc.workload.mysql.MySQLMovieWriter import MySQLMovieWriter


class QuerySource:
    METHODS: ClassVar[dict[str, str]] = {
        "R1": "search_movies",
        "R2": "search_movies",
        "R3": "top_movies_by_genre",
        "R4": "ratings_per_year",
        "R5": "user_stats",
        "R6": "movie_page",
        "R7": "user_history",
        "R8": "filmography",
        "R9": "nearby_genres",
        "R10": "nearby_pairs",
        "W1": "rate_movie",
        "W2": "update_rating",
        "W3": "delete_rating",
        "W4": "delete_user",
    }

    @classmethod
    def of(cls, operation: str) -> tuple[str, str]:
        """The method of each store that answers it: MySQL first, then MongoDB."""
        name = cls.METHODS[operation]
        mysql, mongo = (
            (MySQLMovieReader, MongoMovieReader)
            if operation.startswith("R")
            else (MySQLMovieWriter, MongoMovieWriter)
        )
        return inspect.getsource(getattr(mysql, name)), inspect.getsource(getattr(mongo, name))
