from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, override

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.credits.mongo.CreditsCollection import CreditsCollection
from reldoc.credits.mongo.PeopleCollection import PeopleCollection
from reldoc.ingestion.batch.LoadPlanBase import LoadPlanBase
from reldoc.ratings.mongo.RatingsCollection import RatingsCollection
from reldoc.ratings.mongo.UsersCollection import UsersCollection

if TYPE_CHECKING:
    from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
    from reldoc.framework.etl.contracts.TableSet import TableSet


class MongoLoadPlan(LoadPlanBase):
    SCHEMAS: ClassVar[dict[str, dict[str, Any]]] = {
        collection.NAME: collection.SCHEMA
        for collection in (
            MoviesCollection,
            UsersCollection,
            RatingsCollection,
            CreditsCollection,
            PeopleCollection,
        )
    }

    @classmethod
    @override
    def _independent(cls, tables: TableSet) -> list[TablePlanDto]:
        return [PeopleCollection.plan(tables), UsersCollection.plan(tables)]

    @classmethod
    @override
    def _movies(cls, tables: TableSet) -> list[TablePlanDto]:
        return [MoviesCollection.plan(tables)]

    @classmethod
    @override
    def _dependent(cls, tables: TableSet) -> list[TablePlanDto]:
        return [CreditsCollection.plan(tables), RatingsCollection.plan(tables)]
