from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from sqlalchemy import event

from reldoc.tuning.plans.contracts.IPlanCapture import IPlanCapture
from reldoc.tuning.plans.PlannedOperations import PlannedOperations

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine

    from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
    from reldoc.workload.contracts.IMovieReader import IMovieReader


class MySQLPlanCapture(IPlanCapture[str]):
    def __init__(self, read_engine: Engine, explain_engine: Engine) -> None:
        self._read_engine = read_engine
        self._explain_engine = explain_engine

    @override
    def capture(self, store: IMovieReader, inputs: PlanInputsDto) -> dict[str, list[str]]:
        captured: list[tuple[str, Any]] = []

        def remember(
            _connection: object,
            _cursor: object,
            statement: str,
            parameters: Any,  # noqa: ANN401 - whatever the driver takes
            _context: object,
            _executemany: object,
        ) -> None:
            captured.append((statement, parameters))

        event.listen(self._read_engine, "before_cursor_execute", remember)
        plans: dict[str, list[str]] = {}
        try:
            for kind, operation in PlannedOperations.of(store, inputs).items():
                captured.clear()
                operation()
                with self._explain_engine.connect() as connection:
                    plans[kind] = [
                        str(connection.exec_driver_sql(f"EXPLAIN ANALYZE {sql}", params).scalar())
                        for sql, params in captured
                    ]
        finally:
            event.remove(self._read_engine, "before_cursor_execute", remember)
        return plans
