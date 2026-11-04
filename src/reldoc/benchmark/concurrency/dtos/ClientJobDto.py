from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.dtos.WorkloadDataDto import WorkloadDataDto
    from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice
    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.workload.model.Ids import UserId


@dataclass(frozen=True, slots=True)
class ClientJobDto:
    target: Target
    user_id: UserId
    seed: int
    choice: MovieChoice
    duration_s: float
    read_share: float
    data: WorkloadDataDto
