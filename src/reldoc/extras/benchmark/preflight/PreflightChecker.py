from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from reldoc.benchmark.reporting.EngineStateReader import EngineStateReader
from reldoc.benchmark.reporting.EnvironmentSnapshot import EnvironmentSnapshot
from reldoc.extras.benchmark.preflight.dtos.PreconditionDto import PreconditionDto
from reldoc.framework.core.config.AppSettings import AppSettings
from reldoc.framework.core.config.enums.Target import Target
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog

if TYPE_CHECKING:
    from reldoc.bootstrap.Workbench import Workbench


class PreflightChecker:
    FULL_DURABILITY: ClassVar[dict[Target, dict[str, Any]]] = {
        Target.MYSQL: {"log_bin": True, "sync_binlog": 1, "innodb_flush_log_at_trx_commit": 1},
        Target.MONGO: {"w": "majority", "j": True},
    }

    def __init__(self, workbench: Workbench) -> None:
        self._workbench = workbench

    def check(self, *, optimized: bool) -> list[PreconditionDto]:
        app = self._workbench.settings.app
        snapshot = EnvironmentSnapshot.take()
        database_cpus = EnvironmentSnapshot.cpu_list(snapshot["db_cpuset"])
        indexes = {kit.target: kit.index_manager().current() for kit in self._workbench.kits}
        durability = {
            target: state["durability"]
            for target, state in EngineStateReader.state(self._workbench).items()
        }
        return [
            PreconditionDto("turbo off", snapshot["turbo_off"] == "1", snapshot["turbo_off"]),
            PreconditionDto("SMT off", snapshot["smt"] == "off", snapshot["smt"]),
            PreconditionDto(
                "governor is performance",
                snapshot["governor"] == "performance",
                snapshot["governor"],
            ),
            PreconditionDto(
                "client apart from the databases",
                bool(database_cpus) and not database_cpus & set(snapshot["client_cpus"]),
                f"client {snapshot['client_cpus']}, databases {sorted(database_cpus)}",
            ),
            PreconditionDto(
                "code version is known",
                app.code_version != AppSettings.UNKNOWN_VERSION,
                app.code_version,
            ),
            PreconditionDto(
                "indexes as expected",
                indexes == self.expected_indexes(optimized=optimized),
                str(indexes),
            ),
            PreconditionDto("full durability", durability == self.FULL_DURABILITY, str(durability)),
        ]

    @staticmethod
    def expected_indexes(*, optimized: bool) -> dict[Target, set[str]]:
        if not optimized:
            return {target: set() for target in Target.all()}
        kept = IndexCatalog.selected(IndexCatalog.KEPT)
        return {
            Target.MYSQL: {index.name for group in kept for index in group.mysql},
            Target.MONGO: {index.name for group in kept for index in group.mongo},
        }
