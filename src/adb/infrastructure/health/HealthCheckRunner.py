from __future__ import annotations

from typing import TYPE_CHECKING

from adb.infrastructure.connections.MongoConnection import MongoConnection
from adb.infrastructure.connections.MySQLConnection import MySQLConnection
from adb.infrastructure.connections.RedisConnection import RedisConnection
from adb.infrastructure.health.MongoHealthCheck import MongoHealthCheck
from adb.infrastructure.health.MySQLHealthCheck import MySQLHealthCheck
from adb.infrastructure.health.RedisHealthCheck import RedisHealthCheck

if TYPE_CHECKING:
    from adb.core.config.Settings import Settings
    from adb.infrastructure.health.HealthCheck import HealthCheck
    from adb.infrastructure.health.HealthCheckStatus import HealthCheckStatus


class HealthCheckRunner:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def run(self) -> list[HealthCheckStatus]:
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
