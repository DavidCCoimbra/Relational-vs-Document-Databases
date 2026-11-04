from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.framework.etl.steps.DriverRows import DriverRows

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet


class CreditsRows:
    CAST_COLUMNS: ClassVar[dict[str, str]] = {"character": "character_name", "order": "cast_order"}

    @staticmethod
    def people(tables: TableSet) -> TablePlanDto:
        return TablePlanDto("people", DriverRows.of(tables["people"]))

    @classmethod
    def credits(cls, tables: TableSet) -> list[TablePlanDto]:
        cast = DriverRows.of(tables["cast_credits"].rename(columns=cls.CAST_COLUMNS))
        return [
            TablePlanDto("cast_credits", cast),
            TablePlanDto("crew_credits", DriverRows.of(tables["crew_credits"])),
        ]
