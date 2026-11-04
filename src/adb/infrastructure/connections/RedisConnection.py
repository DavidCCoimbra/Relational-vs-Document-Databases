from __future__ import annotations

from typing import TYPE_CHECKING

from redis import Redis

from adb.infrastructure.connections.Connection import Connection

if TYPE_CHECKING:
    from adb.core.config.RedisSettings import RedisSettings


class RedisConnection(Connection["Redis"]):
    def __init__(self, settings: RedisSettings) -> None:
        super().__init__()
        self._settings = settings

    def _open(self) -> Redis:
        return Redis(
            host=self._settings.host,
            port=self._settings.port,
            password=self._settings.password.get_secret_value() or None,
            db=self._settings.db,
            client_name="adb-movies",
        )

    def _close(self, resource: Redis) -> None:
        resource.close()
