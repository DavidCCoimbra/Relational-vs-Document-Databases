from __future__ import annotations

import ast
import math
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from typing import Any, ClassVar

type CreditsRow = tuple[int, str, str]
"""One movie: its id, and its cast and crew as text."""
type ParsedCredits = tuple[list[dict[str, Any]], list[dict[str, Any]]]
"""One movie's cast and crew, one dict per person."""


class CreditsParser:
    CHUNK: ClassVar[int] = 128
    PARALLEL_CUTOFF_MOVIES: ClassVar[int] = 2_000

    @staticmethod
    def parse_movie(row: CreditsRow) -> ParsedCredits:
        movie, cast_text, crew_text = row
        return (
            [{"movie_id": movie, **person} for person in ast.literal_eval(cast_text)],
            [{"movie_id": movie, **person} for person in ast.literal_eval(crew_text)],
        )

    @classmethod
    def parse_all(
        cls,
        rows: list[CreditsRow],
        workers: int,
    ) -> list[ParsedCredits]:
        if workers == 1 or len(rows) < cls.PARALLEL_CUTOFF_MOVIES:
            return [cls.parse_movie(row) for row in rows]

        split = cls.forked_share(len(rows), workers)
        spawn = multiprocessing.get_context("spawn")

        with ProcessPoolExecutor(max_workers=workers - 1, mp_context=spawn) as pool:
            forked = pool.map(cls.parse_movie, rows[:split], chunksize=cls.CHUNK)
            computed = [cls.parse_movie(row) for row in rows[split:]]
            return [*forked, *computed]

    @staticmethod
    def forked_share(total: int, workers: int) -> int:
        return total - math.ceil(total / workers)
