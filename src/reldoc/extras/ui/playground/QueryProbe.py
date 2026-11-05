from __future__ import annotations

import json
import time
from typing import TYPE_CHECKING, Any

from pymongo import monitoring
from sqlalchemy import event
from sqlalchemy.engine import Engine

from reldoc.benchmark.answers.PlainValue import PlainValue
from reldoc.extras.ui.playground.dtos.ProbedCallDto import ProbedCallDto
from reldoc.extras.ui.playground.PlaygroundQueries import PlaygroundQueries
from reldoc.framework.core.config.enums.Target import Target
from reldoc.tuning.plans.MongoCommandListener import MongoCommandListener
from reldoc.tuning.plans.MongoExplainSummary import MongoExplainSummary
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

if TYPE_CHECKING:
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.extras.ui.playground.dtos.PlaygroundInputsDto import PlaygroundInputsDto
    from reldoc.workload.contracts.IProbedStore import IProbedStore


class QueryProbe:
    """Created before the `Workbench`: MongoDB only reports to listeners registered first."""

    def __init__(self) -> None:
        self._mongo = MongoCommandListener()
        monitoring.register(self._mongo)
        self._sql: list[tuple[str, Any]] = []
        self._listening = False
        event.listen(Engine, "before_cursor_execute", self._remember)
        self._stores: dict[tuple[Target, bool], IProbedStore] = {}

    def run(
        self, workbench: Workbench, operation: str, inputs: PlaygroundInputsDto, *, optimized: bool
    ) -> dict[Target, ProbedCallDto]:
        call = PlaygroundQueries.call(operation)
        found: dict[Target, ProbedCallDto] = {}
        for kit in workbench.kits:
            key = (kit.target, optimized)
            if key not in self._stores:
                self._stores[key] = kit.store(StoreImprovementsDto.all() if optimized else None)
            self._sql.clear()
            self._mongo.commands.clear()
            self._listening = self._mongo.active = True
            start = time.perf_counter_ns()
            try:
                result = call(self._stores[key], inputs)
            except Exception as error:  # noqa: BLE001 - shown on the page, next to the other database
                found[kit.target] = ProbedCallDto(
                    kit.target.value, None, None, error=f"{type(error).__name__}: {error}"
                )
                continue
            finally:
                self._listening = self._mongo.active = False
            elapsed = (time.perf_counter_ns() - start) / 1e6
            if kit.target is Target.MYSQL:
                sent = [self._sql_text(sql, params) for sql, params in self._sql]
                plans = self._mysql_plans(workbench)
            else:
                sent = [
                    json.dumps(command, default=str, indent=2) for command in self._mongo.commands
                ]
                plans = self._mongo_plans(workbench)
            found[kit.target] = ProbedCallDto(
                kit.target.value, elapsed, PlainValue.of(result), sent, plans
            )
        return found

    def _mysql_plans(self, workbench: Workbench) -> list[str]:
        with workbench.mysql.engine.connect() as connection:
            return [
                str(connection.exec_driver_sql(f"EXPLAIN ANALYZE {sql}", params).scalar())
                for sql, params in self._sql
            ]

    def _mongo_plans(self, workbench: Workbench) -> list[str]:
        database = workbench.mongo.database
        return [
            json.dumps(
                MongoExplainSummary.of(
                    database.command({"explain": command, "verbosity": "executionStats"})
                ),
                indent=2,
            )
            for command in self._mongo.commands
        ]

    def _remember(
        self,
        _connection: object,
        _cursor: object,
        statement: str,
        parameters: Any,  # noqa: ANN401 - whatever the driver takes
        _context: object,
        _executemany: object,
    ) -> None:
        if self._listening:
            self._sql.append((statement, parameters))

    @staticmethod
    def _sql_text(statement: str, parameters: Any) -> str:  # noqa: ANN401
        return f"{statement}\n-- parameters: {parameters}"
