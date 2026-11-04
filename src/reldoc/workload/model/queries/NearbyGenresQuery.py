from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar

from reldoc.workload.errors.InvalidValueError import InvalidValueError

if TYPE_CHECKING:
    from reldoc.workload.model.GeoPoint import GeoPoint


@dataclass(frozen=True, slots=True)
class NearbyGenresQuery:
    EARTH_RADIUS_KM: ClassVar[float] = 6370.986
    """The sphere of MySQL's `ST_Distance_Sphere`; MongoDB's `$centerSphere` is given the same,
    so both draw exactly the same circle."""

    center: GeoPoint
    radius_km: float
    min_ratings: int = 1

    def __post_init__(self) -> None:
        if not 0 < self.radius_km < self.EARTH_RADIUS_KM:
            msg = f"radius out of range: {self.radius_km} km"
            raise InvalidValueError(msg)
        if self.min_ratings < 1:
            msg = f"min_ratings must be at least 1, got {self.min_ratings}"
            raise InvalidValueError(msg)

    @property
    def radius_m(self) -> float:
        return self.radius_km * 1000

    @property
    def radius_radians(self) -> float:
        return self.radius_km / self.EARTH_RADIUS_KM
