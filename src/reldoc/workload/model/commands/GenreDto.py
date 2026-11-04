from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import GenreId


@dataclass(frozen=True, slots=True)
class GenreDto:
    genre_id: GenreId
    name: str
