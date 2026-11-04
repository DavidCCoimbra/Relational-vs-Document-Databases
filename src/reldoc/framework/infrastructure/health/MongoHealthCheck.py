from __future__ import annotations

from typing import TYPE_CHECKING

from pymongo.errors import PyMongoError

from reldoc.framework.core.errors.ServiceUnavailableError import ServiceUnavailableError
from reldoc.framework.infrastructure.health.abstracts.HealthCheckBase import HealthCheckBase

if TYPE_CHECKING:
    from pymongo import MongoClient

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class MongoHealthCheck(HealthCheckBase):
    service = "mongo"
    failures = (PyMongoError, ServiceUnavailableError, OSError)

    def __init__(self, client: MongoClient[MongoDocument]) -> None:
        self._client = client

    def probe(self) -> str:
        hello = self._client.admin.command("hello")
        if not hello.get("isWritablePrimary"):
            msg = "the node is not the replica set primary"
            raise ServiceUnavailableError(msg)
        version = self._client.server_info()["version"]
        return f"MongoDB {version}, replica set {hello.get('setName')}"
