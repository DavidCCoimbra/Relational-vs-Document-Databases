from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from sqlalchemy import TextClause, text

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine


class MySQLServerState:
    ROWS_READ: ClassVar[TextClause] = text(
        "SELECT VARIABLE_VALUE FROM performance_schema.global_status"
        " WHERE VARIABLE_NAME = 'Innodb_rows_read'"
    )
    VARIABLES: ClassVar[TextClause] = text(
        "SELECT @@log_bin, @@sync_binlog, @@innodb_flush_log_at_trx_commit,"
        " @@innodb_buffer_pool_size"
    )
    STATUS: ClassVar[TextClause] = text(
        "SHOW GLOBAL STATUS WHERE Variable_name IN ("
        "'Uptime', 'Innodb_buffer_pool_pages_data', 'Innodb_buffer_pool_pages_dirty', "
        "'Innodb_buffer_pool_pages_free', 'Innodb_buffer_pool_reads', "
        "'Innodb_buffer_pool_read_requests', 'Innodb_data_fsyncs', 'Innodb_os_log_fsyncs', "
        "'Binlog_cache_use')"
    )

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def hostname(self) -> str:
        with self._engine.connect() as connection:
            return str(connection.execute(text("SELECT @@hostname")).scalar_one())

    def rows_read(self) -> int:
        with self._engine.connect() as connection:
            return int(connection.execute(self.ROWS_READ).scalar_one())

    def read(self) -> dict[str, Any]:
        with self._engine.connect() as connection:
            log_bin, sync_binlog, flush, pool = connection.execute(self.VARIABLES).one()
            status = {name: int(value) for name, value in connection.execute(self.STATUS)}
        return {
            "durability": {
                "log_bin": bool(log_bin),
                "sync_binlog": int(sync_binlog),
                "innodb_flush_log_at_trx_commit": int(flush),
            },
            "buffer_pool_bytes": int(pool),
            "status": status,
        }
