from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd

from reldoc.framework.etl.contracts.IExtractor import IExtractor

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from reldoc.framework.etl.contracts.TableSet import TableSet


class CitiesExtractor(IExtractor):
    FILE: ClassVar[str] = "world-cities-database.csv"
    COLUMNS: ClassVar[dict[str, str]] = {
        "Città": "name",
        "ISO2": "country",
        "Popolazione": "population",
        "Latitudine": "latitude",
        "Longitudine": "longitude",
    }
    """The file comes with Italian headers; only these are kept, in English."""

    def __init__(self, raw_dir: Path) -> None:
        self._path = raw_dir / self.FILE

    @property
    @override
    def source(self) -> str:
        return "geonames"

    @property
    @override
    def inputs(self) -> Sequence[Path]:
        return [self._path]

    @override
    def extract(self) -> TableSet:
        cities = pd.read_csv(self._path, usecols=list(self.COLUMNS), keep_default_na=False)
        return {"raw_cities": cities.rename(columns=self.COLUMNS)}
