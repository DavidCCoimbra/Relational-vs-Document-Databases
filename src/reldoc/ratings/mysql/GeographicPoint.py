from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, override

from sqlalchemy import func
from sqlalchemy.types import UserDefinedType

if TYPE_CHECKING:
    from collections.abc import Callable

    from sqlalchemy.engine import Dialect
    from sqlalchemy.sql.elements import ColumnElement

type LongLat = tuple[float, float]


class GeographicPoint(UserDefinedType[LongLat]):
    """A `POINT` in WGS 84 (SRID 4326), always written and read as (longitude, latitude): MySQL's
    own order for 4326 is latitude first, so the axis order is said on every conversion."""

    SRID: ClassVar[int] = 4326
    AXIS_ORDER: ClassVar[str] = "axis-order=long-lat"
    cache_ok = True

    @override
    def get_col_spec(self, **kw: Any) -> str:
        return f"POINT SRID {self.SRID}"

    @override
    def bind_processor(self, dialect: Dialect) -> Callable[[LongLat | None], str | None]:
        return lambda value: None if value is None else self.wkt(value)

    @override
    def bind_expression(self, bindvalue: Any) -> ColumnElement[Any]:
        return func.ST_GeomFromText(bindvalue, self.SRID, self.AXIS_ORDER)

    @override
    def column_expression(self, colexpr: Any) -> ColumnElement[Any]:
        return func.ST_AsText(colexpr, self.AXIS_ORDER)

    @override
    def result_processor(
        self, dialect: Dialect, coltype: object
    ) -> Callable[[str | None], LongLat | None]:
        return lambda value: None if value is None else self.parse(value)

    @staticmethod
    def wkt(value: LongLat) -> str:
        longitude, latitude = value
        return f"POINT({longitude!r} {latitude!r})"

    @staticmethod
    def parse(text: str) -> LongLat:
        longitude, latitude = text.removeprefix("POINT(").removesuffix(")").split()
        return float(longitude), float(latitude)
