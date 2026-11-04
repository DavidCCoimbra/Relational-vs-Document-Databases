from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, ClassVar

from reldoc.catalog.etl.CleanMoviesTransformer import CleanMoviesTransformer
from reldoc.catalog.etl.TmdbExtractor import TmdbExtractor
from reldoc.extras.ingestion.sample.dtos.SampleStatsDto import SampleStatsDto
from reldoc.framework.etl.dtos.RunContextDto import RunContextDto
from reldoc.ratings.etl.MovieLensExtractor import MovieLensExtractor
from reldoc.ratings.etl.RatingLinker import RatingLinker
from reldoc.ratings.etl.UserSampler import UserSampler

if TYPE_CHECKING:
    from collections.abc import Sequence

    import pandas as pd

    from reldoc.framework.core.config.enums.DataLevel import DataLevel
    from reldoc.framework.core.config.Settings import Settings


class SampleChecker:
    RANKED_MIN_RATINGS: ClassVar[int] = 20
    """Movies with fewer ratings in the sample have averages too noisy to rank."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def check_seeds(self, level: DataLevel, seeds: Sequence[int]) -> list[SampleStatsDto]:
        """The population first, then one row per seed. Reads the raw CSVs once."""
        raw_dir = self._settings.app.raw_dir
        raw = {**TmdbExtractor(raw_dir).extract(), **MovieLensExtractor(raw_dir).extract()}
        context = RunContextDto(seed=0, level=level, code_version=self._settings.app.code_version)
        population = RatingLinker.link(CleanMoviesTransformer().transform(raw, context)).ratings
        rows = [self.describe(population, population, None)]
        rows.extend(
            self.describe(
                UserSampler.whole_users(population, level.rating_target, seed), population, seed
            )
            for seed in seeds
        )
        return rows

    @classmethod
    def describe(
        cls, sample: pd.DataFrame, population: pd.DataFrame, seed: int | None
    ) -> SampleStatsDto:
        per_user = sample.groupby("userId").size()
        ranked = sample.groupby("movieId")["rating"].agg(["mean", "size"])
        ranked = ranked.loc[ranked["size"].ge(cls.RANKED_MIN_RATINGS)]
        population_means = population.groupby("movieId")["rating"].mean()

        correlation = (
            cls._spearman(ranked["mean"], population_means.loc[ranked.index])
            if len(ranked) > 1 and seed is not None
            else None
        )

        return SampleStatsDto(
            seed=seed,
            ratings=len(sample),
            users=int(sample["userId"].nunique()),
            movies=int(sample["movieId"].nunique()),
            median_ratings_per_user=float(per_user.median()),
            mean_rating=float(sample["rating"].mean()),
            ranked_movies=len(ranked),
            rank_correlation=correlation,
        )

    @staticmethod
    def as_records(rows: Sequence[SampleStatsDto]) -> list[dict[str, object]]:
        return [asdict(row) for row in rows]

    @staticmethod
    def _spearman(left: pd.Series[float], right: pd.Series[float]) -> float:
        """Pearson's correlation of the ranks: pandas' own Spearman needs SciPy."""
        return float(left.rank().corr(right.rank()))
