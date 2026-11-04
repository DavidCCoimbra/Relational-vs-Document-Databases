from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from reldoc.tuning.plans.contracts.IPlanCapture import IPlanCapture
from reldoc.tuning.plans.MongoExplainSummary import MongoExplainSummary
from reldoc.tuning.plans.PlannedOperations import PlannedOperations

if TYPE_CHECKING:
    from pymongo.database import Database

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument
    from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
    from reldoc.tuning.plans.MongoCommandListener import MongoCommandListener
    from reldoc.workload.contracts.IMovieReader import IMovieReader


class MongoPlanCapture(IPlanCapture[dict[str, Any]]):
    def __init__(self, listener: MongoCommandListener, database: Database[MongoDocument]) -> None:
        self._listener = listener
        self._database = database

    @override
    def capture(
        self, store: IMovieReader, inputs: PlanInputsDto
    ) -> dict[str, list[dict[str, Any]]]:
        listener = self._listener
        plans: dict[str, list[dict[str, Any]]] = {}
        for kind, operation in PlannedOperations.of(store, inputs).items():
            listener.commands = []
            listener.active = True
            try:
                operation()
            finally:
                listener.active = False
            plans[kind] = [
                MongoExplainSummary.of(
                    self._database.command("explain", command, verbosity="executionStats")
                )
                for command in listener.commands
            ]
        return plans
