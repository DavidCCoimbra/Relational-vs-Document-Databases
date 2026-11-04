from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.catalog.mysql.CatalogRows import CatalogRows
from reldoc.credits.mysql.CreditsRows import CreditsRows
from reldoc.ingestion.batch.LoadPlanBase import LoadPlanBase
from reldoc.ratings.mysql.RatingsRows import RatingsRows

if TYPE_CHECKING:
    from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
    from reldoc.framework.etl.contracts.TableSet import TableSet


class MySQLLoadPlan(LoadPlanBase):
    @classmethod
    @override
    def _independent(cls, tables: TableSet) -> list[TablePlanDto]:
        dictionaries, _, _ = CatalogRows.plans(tables)
        return [*dictionaries, CreditsRows.people(tables), RatingsRows.users(tables)]

    @classmethod
    @override
    def _movies(cls, tables: TableSet) -> list[TablePlanDto]:
        _, movies, _ = CatalogRows.plans(tables)
        return movies

    @classmethod
    @override
    def _dependent(cls, tables: TableSet) -> list[TablePlanDto]:
        _, _, links = CatalogRows.plans(tables)
        return [*links, *CreditsRows.credits(tables), RatingsRows.ratings(tables)]
