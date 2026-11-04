from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import PersonId


@dataclass(frozen=True, slots=True)
class CastCreditDto:
    credit_id: str
    person_id: PersonId
    character: str
    order: int
