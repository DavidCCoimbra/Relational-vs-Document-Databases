from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import PersonId


@dataclass(frozen=True, slots=True)
class CastMemberDto:
    person_id: PersonId
    name: str
    character: str
    order: int
