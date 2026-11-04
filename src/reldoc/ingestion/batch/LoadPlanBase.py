from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
    from reldoc.framework.etl.contracts.TableSet import TableSet


class LoadPlanBase(ABC):
    @classmethod
    def levels(cls, tables: TableSet) -> list[list[TablePlanDto]]:
        return [cls._independent(tables), cls._movies(tables), cls._dependent(tables)]

    @classmethod
    @abstractmethod
    def _independent(cls, tables: TableSet) -> list[TablePlanDto]:
        """What points to nothing else: people, users and any lookup tables."""

    @classmethod
    @abstractmethod
    def _movies(cls, tables: TableSet) -> list[TablePlanDto]: ...

    @classmethod
    @abstractmethod
    def _dependent(cls, tables: TableSet) -> list[TablePlanDto]:
        """What points to the movies: ratings, credits and any link tables."""
