from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


@dataclass(frozen=True, slots=True)
class LinkedRatingsDto:
    links: pd.DataFrame
    ratings: pd.DataFrame
    to_tmdb: dict[int, int]
