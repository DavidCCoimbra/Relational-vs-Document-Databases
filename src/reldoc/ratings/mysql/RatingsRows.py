from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.framework.etl.steps.DriverRows import DriverRows

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet


class RatingsRows:
    @staticmethod
    def users(tables: TableSet) -> TablePlanDto:
        return TablePlanDto("users", DriverRows.of(tables["users"]))

    @staticmethod
    def ratings(tables: TableSet) -> TablePlanDto:
        return TablePlanDto("ratings", DriverRows.of(tables["ratings"]))
