from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd

from reldoc.framework.etl.contracts.IExtractor import IExtractor

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from reldoc.framework.etl.contracts.TableSet import TableSet


class TmdbExtractor(IExtractor):
    METADATA_FILE: ClassVar[str] = "movies_metadata.csv"
    KEYWORDS_FILE: ClassVar[str] = "keywords.csv"

    def __init__(self, raw_dir: Path) -> None:
        self._metadata = raw_dir / self.METADATA_FILE
        self._keywords = raw_dir / self.KEYWORDS_FILE

    @property
    @override
    def source(self) -> str:
        return "tmdb"

    @property
    @override
    def inputs(self) -> Sequence[Path]:
        return [self._metadata, self._keywords]

    @override
    def extract(self) -> TableSet:
        return {
            "raw_movies": pd.read_csv(self._metadata, dtype=str),
            "raw_keywords": pd.read_csv(self._keywords, dtype=str),
        }
