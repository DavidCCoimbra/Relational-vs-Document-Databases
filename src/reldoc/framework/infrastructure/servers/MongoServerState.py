from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    from pymongo import MongoClient

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class MongoServerState:
    WIRED_TIGER_CACHE: ClassVar[tuple[str, ...]] = (
        "maximum bytes configured",
        "bytes currently in the cache",
        "tracked dirty bytes in the cache",
        "pages read into cache",
        "pages written from cache",
    )
    CHECKPOINT_COUNTERS: ClassVar[frozenset[str]] = frozenset(
        {
            "total succeed number of checkpoints",
            "checkpoints skipped because database was clean",
            "transaction checkpoints",
        }
    )

    def __init__(self, client: MongoClient[MongoDocument]) -> None:
        self._client = client

    def hostname(self) -> str:
        return str(self._server_status()["host"]).partition(":")[0]

    def rows_read(self) -> int:
        executor = self._server_status()["metrics"]["queryExecutor"]
        return int(executor["scannedObjects"])

    def read(self) -> dict[str, Any]:
        server = self._server_status()
        wired_tiger = server["wiredTiger"]
        cache = wired_tiger["cache"]
        checkpoints = {**wired_tiger.get("transaction", {}), **wired_tiger.get("checkpoint", {})}
        return {
            "durability": self._client.write_concern.document,
            "uptime_s": int(server["uptime"]),
            "cache": {name: int(cache[name]) for name in self.WIRED_TIGER_CACHE if name in cache},
            "checkpoints": {
                name: int(value)
                for name, value in checkpoints.items()
                if isinstance(value, int) and name in self.CHECKPOINT_COUNTERS
            },
        }

    def _server_status(self) -> dict[str, Any]:
        return self._client.admin.command("serverStatus")
