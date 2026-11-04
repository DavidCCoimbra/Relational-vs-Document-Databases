from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.infrastructure.connections.MongoConnection import MongoConnection
from reldoc.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.infrastructure.connections.RedisConnection import RedisConnection
from reldoc.infrastructure.health.MongoHealthCheck import MongoHealthCheck
from reldoc.infrastructure.health.MySQLHealthCheck import MySQLHealthCheck
from reldoc.infrastructure.health.RedisHealthCheck import RedisHealthCheck

if TYPE_CHECKING:
    from reldoc.core.config.Settings import Settings
    from reldoc.infrastructure.health.HealthCheck import HealthCheck
    from reldoc.infrastructure.health.HealthCheckStatusDto import HealthCheckStatusDto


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
            checks: list[HealthCheck] = [
                MySQLHealthCheck(engine),
                MongoHealthCheck(mongo),
                RedisHealthCheck(redis),
            ]
            return [check.run() for check in checks]
