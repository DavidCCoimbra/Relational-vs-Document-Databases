from __future__ import annotations

from typing import ClassVar


class StoredAverageSchema:
    """The names the stored-average improvement adds: the queries use them, tuning creates them."""

    FIELD: ClassVar[str] = "average_rating"
    MYSQL_INDEX: ClassVar[str] = "imp_movies_average"
    MONGO_INDEX: ClassVar[str] = "imp_movies_genre_average"
