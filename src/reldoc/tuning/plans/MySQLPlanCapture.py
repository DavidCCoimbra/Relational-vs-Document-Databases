from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from sqlalchemy import event

from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.tuning.plans.IPlanCapture import IPlanCapture
from reldoc.tuning.plans.PlannedOperations import PlannedOperations
from reldoc.workload.mysql.MySQLMovieStore import MySQLMovieStore

if TYPE_CHECKING:
    from reldoc.framework.core.config.Settings import Settings
    from reldoc.tuning.plans.PlanInputsDto import PlanInputsDto
    from reldoc.workload.improvements.StoreImprovements import StoreImprovements


class MySQLPlanCapture(IPlanCapture[str]):
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @override
    def capture(
        self, inputs: PlanInputsDto, improvements: StoreImprovements | None = None
    ) -> dict[str, list[str]]:
        mysql = self._settings.mysql
        engine = MySQLConnection(mysql, pool_size=1).open()
        read_engine = MySQLConnection(mysql, pool_size=1, autocommit=True).open()
        store = MySQLMovieStore(engine, read_engine, improvements)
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

        event.listen(read_engine, "before_cursor_execute", remember)
        plans: dict[str, list[str]] = {}
        try:
            for kind, operation in PlannedOperations.of(store, inputs).items():
                captured.clear()
                operation()
                with engine.connect() as connection:
                    plans[kind] = [
                        str(connection.exec_driver_sql(f"EXPLAIN ANALYZE {sql}", params).scalar())
                        for sql, params in captured
                    ]
        finally:
            store.close()
        return plans
