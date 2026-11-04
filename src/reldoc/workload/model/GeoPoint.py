from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from reldoc.workload.errors.InvalidValueError import InvalidValueError


@dataclass(frozen=True, slots=True)
class GeoPoint:
    MAX_LONGITUDE: ClassVar[float] = 180.0
    MAX_LATITUDE: ClassVar[float] = 90.0

    longitude: float
    latitude: float

    def __post_init__(self) -> None:
        if abs(self.longitude) > self.MAX_LONGITUDE or abs(self.latitude) > self.MAX_LATITUDE:
            msg = f"invalid location: ({self.longitude}, {self.latitude})"
            raise InvalidValueError(msg)
