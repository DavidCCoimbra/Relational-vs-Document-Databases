from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import numpy as np

from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto


class LocateUsersTransformer(ITransformer):
    BIGGEST_CITIES: ClassVar[int] = 100
    SPREAD_KM: ClassVar[float] = 15.0
    KM_PER_DEGREE: ClassVar[float] = 111.32

    @property
    @override
    def name(self) -> str:
        return "locate_users"

    @override
    def transform(self, tables: TableSet, context: RunContextDto) -> TableSet:
        cities = tables["raw_cities"].nlargest(self.BIGGEST_CITIES, "population", keep="first")
        users = tables["users"].sort_values("user_id", ignore_index=True)
        rng = np.random.default_rng(context.seed)

        weights = cities["population"].clip(lower=1).to_numpy(dtype="float64")
        chosen = rng.choice(len(cities), size=len(users), p=weights / weights.sum())
        latitude = cities["latitude"].to_numpy(dtype="float64")[chosen]
        longitude = cities["longitude"].to_numpy(dtype="float64")[chosen]

        distance = np.abs(rng.normal(0.0, self.SPREAD_KM, len(users))) / self.KM_PER_DEGREE
        bearing = rng.uniform(0.0, 2 * np.pi, len(users))
        latitude = np.clip(latitude + distance * np.cos(bearing), -89.9, 89.9)
        stretch = np.cos(np.radians(latitude))
        longitude = (longitude + distance * np.sin(bearing) / stretch + 180.0) % 360.0 - 180.0

        located = users.assign(longitude=longitude.round(6), latitude=latitude.round(6))
        return {**tables, "users": located}
