from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import PersonId


class EmbeddedCast(TypedDict):
    person_id: PersonId
    name: str
    character: str
    order: int
