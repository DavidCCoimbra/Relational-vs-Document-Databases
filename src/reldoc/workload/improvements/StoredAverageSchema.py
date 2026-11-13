from __future__ import annotations

from typing import ClassVar


class StoredAverageSchema:
    FIELD: ClassVar[str] = "average_rating"
    MYSQL_INDEX: ClassVar[str] = "imp_movies_average"
