from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from reldoc.framework.infrastructure.health.abstracts.HealthCheckBase import HealthCheckBase

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine


class MySQLHealthCheck(HealthCheckBase):
    service = "mysql"
    failures = (SQLAlchemyError, OSError)

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def probe(self) -> str:
        with self._engine.connect() as conn:
            version = conn.execute(text("SELECT VERSION()")).scalar_one()
        return f"MySQL {version}"
