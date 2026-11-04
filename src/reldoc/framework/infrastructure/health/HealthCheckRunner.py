from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.framework.infrastructure.connections.MongoConnection import MongoConnection
from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.framework.infrastructure.connections.RedisConnection import RedisConnection
from reldoc.framework.infrastructure.health.MongoHealthCheck import MongoHealthCheck
from reldoc.framework.infrastructure.health.MySQLHealthCheck import MySQLHealthCheck
from reldoc.framework.infrastructure.health.RedisHealthCheck import RedisHealthCheck

if TYPE_CHECKING:
    from reldoc.framework.core.config.Settings import Settings
    from reldoc.framework.infrastructure.health.HealthCheckBase import HealthCheckBase
    from reldoc.framework.infrastructure.health.HealthCheckStatusDto import HealthCheckStatusDto


class HealthCheckRunner:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def run(self) -> list[HealthCheckStatusDto]:
        pool_size = self._settings.app.pool_size
        with (
            MySQLConnection(self._settings.mysql, pool_size=pool_size) as engine,
            MongoConnection(self._settings.mongo, pool_size=pool_size) as mongo,
            RedisConnection(self._settings.redis) as redis,
        ):
            checks: list[HealthCheckBase] = [
                MySQLHealthCheck(engine),
                MongoHealthCheck(mongo),
                RedisHealthCheck(redis),
            ]
            return [check.run() for check in checks]
