from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from pymongo import MongoClient

from reldoc.framework.core.Project import Project
from reldoc.framework.infrastructure.connections.abstracts.ConnectionBase import ConnectionBase

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pymongo.monitoring import CommandListener

    from reldoc.framework.core.config.MongoSettings import MongoSettings

type MongoDocument = dict[str, Any]


class MongoConnection(ConnectionBase["MongoClient[MongoDocument]"]):
    SERVER_SELECTION_TIMEOUT_MS: ClassVar[int] = 5_000

    def __init__(
        self,
        settings: MongoSettings,
        *,
        pool_size: int,
        listeners: Sequence[CommandListener] = (),
    ) -> None:
        super().__init__()
        self._settings = settings
        self._pool_size = pool_size
        self._listeners = listeners

    def _open(self) -> MongoClient[MongoDocument]:
        durable = self._settings.durable_writes
        return MongoClient(
            host=self._settings.host,
            port=self._settings.port,
            username=self._settings.user,
            password=self._settings.password.get_secret_value(),
            authSource=self._settings.auth_source,
            replicaSet=self._settings.replica_set,
            appname=Project.NAME,
            maxPoolSize=self._pool_size,
            w="majority" if durable else 1,
            journal=durable,
            serverSelectionTimeoutMS=self.SERVER_SELECTION_TIMEOUT_MS,
            tz_aware=True,
            uuidRepresentation="standard",
            event_listeners=self._listeners,
        )

    def _close(self, resource: MongoClient[MongoDocument]) -> None:
        resource.close()
