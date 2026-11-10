from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import numpy as np

from reldoc.framework.etl.contracts.ITransformer import ITransformer

if TYPE_CHECKING:
    import numpy.typing as npt
    import pandas as pd

    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto


class LocateUsersTransformer(ITransformer):
    BIGGEST_CITIES: ClassVar[int] = 100
    SPREAD_KM: ClassVar[float] = 15.0
    KM_PER_DEGREE: ClassVar[float] = 111.32
    MAX_LATITUDE: ClassVar[float] = 89.9

    @property
    @override
    def name(self) -> str:
        return "locate_users"

    @override
    def transform(self, tables: TableSet, context: RunContextDto) -> TableSet:
        cities = tables["raw_cities"].nlargest(self.BIGGEST_CITIES, "population", keep="first")
        users = tables["users"].sort_values("user_id", ignore_index=True)
        rng = np.random.default_rng(context.seed)

        latitude, longitude = self._city_centres(cities, len(users), rng)
        latitude, longitude = self._scatter(latitude, longitude, rng)

        located = users.assign(longitude=longitude.round(6), latitude=latitude.round(6))
        return {**tables, "users": located}

    @staticmethod
    def _city_centres(
        cities: pd.DataFrame, size: int, rng: np.random.Generator
    ) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        weights = cities["population"].clip(lower=1).to_numpy(dtype="float64")
        chosen = rng.choice(len(cities), size=size, p=weights / weights.sum())
        latitude = cities["latitude"].to_numpy(dtype="float64")[chosen]
        longitude = cities["longitude"].to_numpy(dtype="float64")[chosen]
        return latitude, longitude

    @classmethod
    def _scatter(
        cls,
        latitude: npt.NDArray[np.float64],
        longitude: npt.NDArray[np.float64],
        rng: np.random.Generator,
    ) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        size = len(latitude)
        distance = np.abs(rng.normal(0.0, cls.SPREAD_KM, size)) / cls.KM_PER_DEGREE
        bearing = rng.uniform(0.0, 2 * np.pi, size)
        latitude = np.clip(
            latitude + distance * np.cos(bearing), -cls.MAX_LATITUDE, cls.MAX_LATITUDE
        )
        longitude_scale = np.cos(np.radians(latitude))
        longitude = (
            longitude + distance * np.sin(bearing) / longitude_scale + 180.0
        ) % 360.0 - 180.0
        return latitude, longitude
