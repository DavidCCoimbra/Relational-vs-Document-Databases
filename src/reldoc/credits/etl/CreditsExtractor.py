from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd

from reldoc.framework.etl.contracts.IExtractor import IExtractor

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from reldoc.framework.etl.contracts.TableSet import TableSet


class CreditsExtractor(IExtractor):
    """Reads the TMDB credits: one row per movie, with its cast and crew as text."""

    CREDITS_FILE: ClassVar[str] = "credits.csv"

    def __init__(self, raw_dir: Path) -> None:
        self._credits = raw_dir / self.CREDITS_FILE

    @property
    @override
    def source(self) -> str:
        return "tmdb_credits"

    @property
    @override
    def inputs(self) -> Sequence[Path]:
        return [self._credits]

    @override
    def extract(self) -> TableSet:
        return {"raw_credits": pd.read_csv(self._credits, dtype={"id": "int64"})}
