from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd

from reldoc.framework.etl.contracts.IExtractor import IExtractor

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from reldoc.framework.etl.contracts.TableSet import TableSet


class MovieLensExtractor(IExtractor):
    RATINGS_FILE: ClassVar[str] = "ratings.csv"
    LINKS_FILE: ClassVar[str] = "links.csv"

    def __init__(self, raw_dir: Path) -> None:
        self._ratings = raw_dir / self.RATINGS_FILE
        self._links = raw_dir / self.LINKS_FILE

    @property
    @override
    def source(self) -> str:
        return "movielens"

    @property
    @override
    def inputs(self) -> Sequence[Path]:
        return [self._ratings, self._links]

    @override
    def extract(self) -> TableSet:
        return {
            "raw_ratings": pd.read_csv(self._ratings),
            "raw_links": pd.read_csv(self._links, dtype={"tmdbId": "Int64"}),
        }
