from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from sqlalchemy import MetaData, create_engine

from reldoc.framework.infrastructure.connections.abstracts.ConnectionBase import ConnectionBase

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine

    from reldoc.framework.core.config.MySQLSettings import MySQLSettings


class MySQLConnection(ConnectionBase["Engine"]):
    metadata: ClassVar[MetaData] = MetaData()

    def __init__(
        self,
        settings: MySQLSettings,
        *,
        pool_size: int,
        autocommit: bool = False,
        explicit_transactions: bool = False,
    ) -> None:
        super().__init__()
        self._settings = settings
        self._pool_size = pool_size
        self._autocommit = autocommit
        self._explicit_transactions = explicit_transactions

    def _open(self) -> Engine:
        if self._autocommit:
            return create_engine(
                self._settings.url(),
                pool_size=self._pool_size,
                max_overflow=0,
                isolation_level="AUTOCOMMIT",
                skip_autocommit_rollback=True,
            )
        return create_engine(
            self._settings.url(),
            pool_size=self._pool_size,
            max_overflow=0,
            pool_reset_on_return=None if self._explicit_transactions else "rollback",
        )

    def _close(self, resource: Engine) -> None:
        resource.dispose()
