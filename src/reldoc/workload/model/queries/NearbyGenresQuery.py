from __future__ import annotations

from dataclasses import dataclass
from typing import override

from reldoc.workload.errors.InvalidValueError import InvalidValueError
from reldoc.workload.model.queries.abstracts.NearbyQueryBase import NearbyQueryBase


@dataclass(frozen=True, slots=True)
class NearbyGenresQuery(NearbyQueryBase):
    @override
    def _check_counts(self) -> None:
        if self.min_ratings < 1:
            msg = f"min_ratings must be at least 1, got {self.min_ratings}"
            raise InvalidValueError(msg)
