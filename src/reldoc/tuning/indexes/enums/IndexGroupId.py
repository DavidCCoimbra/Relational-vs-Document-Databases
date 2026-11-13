from __future__ import annotations

from enum import IntEnum


class IndexGroupId(IntEnum):
    FOREIGN_KEY_PARITY = 1
    GENRE_AND_YEAR = 2
    USER_HISTORY = 3
    RATINGS_PER_YEAR = 4
    NEARBY_RATINGS = 5
    MOVIE_PAGE = 6
