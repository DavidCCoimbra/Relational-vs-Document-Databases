from __future__ import annotations

import random
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, ClassVar

from reldoc.ingestion.verify.contracts.IVerifyReader import IVerifyReader
from reldoc.ingestion.verify.dtos.VerifyCheckDto import VerifyCheckDto
from reldoc.ingestion.verify.dtos.VerifyReportDto import VerifyReportDto
from reldoc.ingestion.verify.MongoVerifyReader import MongoVerifyReader
from reldoc.ingestion.verify.MySQLVerifyReader import MySQLVerifyReader

if TYPE_CHECKING:
    from pymongo.database import Database
    from sqlalchemy.engine import Engine

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument
    from reldoc.ingestion.verify.contracts.IVerifyReader import Totals


class DatabaseVerifier:
    SAMPLE_MOVIES: ClassVar[int] = 200
    DIFFERENCES_SHOWN: ClassVar[int] = 3

    def __init__(self, engine: Engine, database: Database[MongoDocument]) -> None:
        self._mysql = MySQLVerifyReader(engine)
        self._mongo = MongoVerifyReader(database)

    def verify(self, *, seed: int) -> VerifyReportDto:
        """Each database is read on its own thread, so the comparison waits for the slower one
        and not for both in turn. Nothing is measured here, so the overlap costs nothing."""
        with ThreadPoolExecutor(2) as pool:
            mysql_totals = pool.submit(self._mysql.totals)
            mongo_totals = pool.submit(self._mongo.totals)
            mysql, mongo = mysql_totals.result(), mongo_totals.result()
            movies = sorted(mysql[IVerifyReader.STORED_MOVIES])
            sample = random.Random(seed).sample(movies, min(self.SAMPLE_MOVIES, len(movies)))  # noqa: S311 - reproducible, not security
            mysql_movies = pool.submit(self._mysql.movies, sample)
            mongo_movies = pool.submit(self._mongo.movies, sample)
            broken = pool.submit(self._mongo.broken_embeddings, sample)
            mysql_locations = pool.submit(self._mysql.locations)
            mongo_locations = pool.submit(self._mongo.locations)
            stale = pool.submit(self._mongo.stale_locations)
            mysql_ratings = pool.submit(self._mysql.ratings, sample)
            mongo_ratings = pool.submit(self._mongo.ratings, sample)
            mysql_credits = pool.submit(self._mysql.credits, sample)
            mongo_credits = pool.submit(self._mongo.credits, sample)
            counts = self.compare("counts", self._mysql.counts(), self._mongo.counts())
            checks = [
                counts,
                *self._totals_checks(mysql, mongo),
                self.compare(
                    f"{len(sample)} movies compared field by field",
                    mysql_movies.result(),
                    mongo_movies.result(),
                ),
                self.compare(
                    f"ratings of the {len(sample)} movies, value and time",
                    mysql_ratings.result(),
                    mongo_ratings.result(),
                ),
                self.compare(
                    f"credits of the {len(sample)} movies, every field",
                    mysql_credits.result(),
                    mongo_credits.result(),
                ),
                self.compare("user locations", mysql_locations.result(), mongo_locations.result()),
                VerifyCheckDto(
                    "rating locations match their users",
                    passed=not stale.result(),
                    detail=f"{stale.result()} ratings with a stale copy",
                ),
                VerifyCheckDto(
                    "embedded subset matches credits",
                    passed=not broken.result(),
                    detail=f"{len(sample) - len(broken.result())} of {len(sample)} movies",
                ),
            ]
        return VerifyReportDto(datetime.now(UTC), seed, checks)

    @classmethod
    def compare(cls, name: str, left: Any, right: Any) -> VerifyCheckDto:  # noqa: ANN401 - any comparable value
        if left == right:
            detail = f"equal values: {len(left)}" if isinstance(left, dict | list) else f"{left}"
            return VerifyCheckDto(name, passed=True, detail=detail)
        if isinstance(left, dict) and isinstance(right, dict):
            keys = [key for key in left.keys() | right.keys() if left.get(key) != right.get(key)]
            shown = {
                str(key): (left.get(key), right.get(key))
                for key in sorted(keys)[: cls.DIFFERENCES_SHOWN]
            }
            return VerifyCheckDto(
                name, passed=False, detail=f"differences: {len(keys)}, e.g.: {shown}"
            )
        return VerifyCheckDto(name, passed=False, detail=f"MySQL={left} MongoDB={right}")

    @classmethod
    def _totals_checks(
        cls, mysql: dict[str, Totals], mongo: dict[str, Totals]
    ) -> list[VerifyCheckDto]:
        """Totals grouped from the ratings, against each other and against those stored."""
        return [
            cls.compare(
                "ratings per movie", mysql[IVerifyReader.BY_MOVIE], mongo[IVerifyReader.BY_MOVIE]
            ),
            cls.compare(
                "ratings per user", mysql[IVerifyReader.BY_USER], mongo[IVerifyReader.BY_USER]
            ),
            cls.compare(
                "movie totals in MySQL vs ratings",
                mysql[IVerifyReader.STORED_MOVIES],
                mysql[IVerifyReader.BY_MOVIE],
            ),
            cls.compare(
                "user totals in MySQL vs ratings",
                mysql[IVerifyReader.STORED_USERS],
                mysql[IVerifyReader.BY_USER],
            ),
            cls.compare(
                "movie totals in MongoDB vs ratings",
                mongo[IVerifyReader.STORED_MOVIES],
                mongo[IVerifyReader.BY_MOVIE],
            ),
            cls.compare(
                "user totals in MongoDB vs ratings",
                mongo[IVerifyReader.STORED_USERS],
                mongo[IVerifyReader.BY_USER],
            ),
        ]
