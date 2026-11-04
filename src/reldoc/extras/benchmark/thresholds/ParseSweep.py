from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

import pandas as pd

from reldoc.credits.etl.CreditsExtractor import CreditsExtractor
from reldoc.credits.etl.CreditsParser import CreditsParser
from reldoc.extras.benchmark.thresholds.ScaleChoice import ScaleChoice
from reldoc.framework.core.bench.Stopwatch import Stopwatch
from reldoc.framework.core.config.AppSettings import AppSettings

if TYPE_CHECKING:
    from reldoc.credits.etl.CreditsParser import CreditsRow
    from reldoc.framework.core.config.Settings import Settings
    from reldoc.framework.etl.contracts.TableSet import TableSet


class ParseSweep:
    CUTOFF_SCALE: ClassVar[tuple[int, ...]] = (
        200,
        500,
        750,
        1_000,
        1_250,
        1_500,
        2_000,
        3_000,
        5_000,
    )
    GRAIN_SCALE: ClassVar[tuple[int, ...]] = (16, 32, 64, 128, 256, 512, 1_024, 2_048)
    REPEATS: ClassVar[int] = 5

    @classmethod
    def run(cls, settings: Settings, tables: TableSet) -> dict[str, Any]:
        rows = cls._rows(settings, tables)
        workers = AppSettings.DEFAULT_PARALLEL_WORKERS
        sizes = [size for size in cls.CUTOFF_SCALE if size < len(rows)] + [len(rows)]
        sequential = {size: cls._times(rows[:size], 1) for size in sizes}
        parallel = {size: cls._times(rows[:size], workers) for size in sizes}
        grains = {grain: cls._times(rows, workers, chunk=grain) for grain in cls.GRAIN_SCALE}
        return {
            "cutoff_movies": ScaleChoice.best_cutoff(sequential, parallel),
            "parse_chunk": ScaleChoice.lowest_median(grains),
            "parse_sequential_s": sequential,
            "parse_parallel_s": parallel,
            "parse_grain_s": grains,
        }

    @staticmethod
    def _rows(settings: Settings, tables: TableSet) -> list[CreditsRow]:
        scope = set(tables["movies"]["movie_id"].tolist())
        path = settings.app.raw_dir / CreditsExtractor.CREDITS_FILE
        raw = pd.read_csv(path, dtype={"id": "int64"}).drop_duplicates("id")
        raw = raw[raw["id"].isin(scope)]
        return list(zip(raw["id"].tolist(), raw["cast"], raw["crew"], strict=True))

    @classmethod
    def _times(
        cls, rows: list[CreditsRow], workers: int, *, chunk: int | None = None
    ) -> list[float]:
        times = []
        for _ in range(cls.REPEATS):
            with Stopwatch() as sw:
                CreditsParser.parse_all(rows, workers, cutoff=0, chunk=chunk)
            times.append(sw.elapsed_ns / 1e9)
        return times
