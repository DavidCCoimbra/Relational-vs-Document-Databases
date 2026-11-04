from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    from reldoc.benchmark.measurement.dtos.OperationSummaryDto import OperationSummaryDto
    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.workload.concurrency.dtos.ContentionDto import ContentionDto


@dataclass(frozen=True, slots=True)
class ConcurrencyResultDto:
    CLIENT_BOUND_SHARE: ClassVar[float] = 0.8

    target: Target
    clients: int
    choice: str
    block: int
    measured: bool
    duration_s: float
    operations: int
    operations_per_s: float
    errors: int
    contention: ContentionDto
    client_cpu_cores: float
    client_cpus: int
    database_cpu_cores: float | None
    total_mismatches: int
    by_kind: tuple[OperationSummaryDto, ...]

    @property
    def client_cpu_share(self) -> float:
        return self.client_cpu_cores / min(self.clients, self.client_cpus)

    @property
    def client_bound(self) -> bool:
        return self.client_cpu_share > self.CLIENT_BOUND_SHARE

    def record(self) -> dict[str, Any]:
        return {
            **asdict(self),
            "client_cpu_share": self.client_cpu_share,
            "client_bound": self.client_bound,
        }
