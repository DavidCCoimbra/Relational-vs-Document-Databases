from __future__ import annotations

from typing import TYPE_CHECKING

from redis import Redis

from reldoc.framework.core.Project import Project
from reldoc.framework.infrastructure.connections.abstracts.ConnectionBase import ConnectionBase

if TYPE_CHECKING:
    from reldoc.extras.framework.core.config.RedisSettings import RedisSettings


class RedisConnection(ConnectionBase["Redis"]):
    def __init__(self, settings: RedisSettings) -> None:
        super().__init__()
        self._settings = settings

    def _open(self) -> Redis:
        return Redis(
            host=self._settings.host,
            port=self._settings.port,
            password=self._settings.password.get_secret_value() or None,
            db=self._settings.db,
            client_name=Project.NAME,
        )

    def _close(self, resource: Redis) -> None:
        resource.close()
