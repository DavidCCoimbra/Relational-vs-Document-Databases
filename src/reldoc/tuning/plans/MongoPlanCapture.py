from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from reldoc.framework.infrastructure.connections.MongoConnection import MongoConnection
from reldoc.tuning.plans.IPlanCapture import IPlanCapture
from reldoc.tuning.plans.MongoCommandListener import MongoCommandListener
from reldoc.tuning.plans.MongoExplainSummary import MongoExplainSummary
from reldoc.tuning.plans.PlannedOperations import PlannedOperations
from reldoc.workload.mongo.MongoMovieStore import MongoMovieStore

if TYPE_CHECKING:
    from reldoc.framework.core.config.Settings import Settings
    from reldoc.tuning.plans.PlanInputsDto import PlanInputsDto
    from reldoc.workload.improvements.StoreImprovements import StoreImprovements


class MongoPlanCapture(IPlanCapture[dict[str, Any]]):
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @override
    def capture(
        self, inputs: PlanInputsDto, improvements: StoreImprovements | None = None
    ) -> dict[str, list[dict[str, Any]]]:
        mongo = self._settings.mongo
        listener = MongoCommandListener()
        client = MongoConnection(mongo, pool_size=1, listeners=[listener]).open()
        store = MongoMovieStore(client, mongo.database, improvements)
        database = client[mongo.database]
        plans: dict[str, list[dict[str, Any]]] = {}
        try:
            for kind, operation in PlannedOperations.of(store, inputs).items():
                listener.commands = []
                listener.active = True
                operation()
                listener.active = False
                plans[kind] = [
                    MongoExplainSummary.of(
                        database.command("explain", command, verbosity="executionStats")
                    )
                    for command in listener.commands
                ]
        finally:
            store.close()
        return plans
