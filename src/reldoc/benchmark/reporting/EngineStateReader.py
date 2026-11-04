from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from sqlalchemy import TextClause, text

from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.framework.core.config.Target import Target

if TYPE_CHECKING:
    from reldoc.bootstrap.Workbench import Workbench


class EngineStateReader:
    MYSQL_VARIABLES: ClassVar[TextClause] = text(
        "SELECT @@log_bin, @@sync_binlog, @@innodb_flush_log_at_trx_commit,"
        " @@innodb_buffer_pool_size, @@hostname"
    )
    MYSQL_STATUS: ClassVar[TextClause] = text(
        "SHOW GLOBAL STATUS WHERE Variable_name IN ("
        "'Uptime', 'Innodb_buffer_pool_pages_data', 'Innodb_buffer_pool_pages_dirty', "
        "'Innodb_buffer_pool_pages_free', 'Innodb_buffer_pool_reads', "
        "'Innodb_buffer_pool_read_requests', 'Innodb_data_fsyncs', 'Innodb_os_log_fsyncs', "
        "'Binlog_cache_use')"
    )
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

    @classmethod
    def state(cls, workbench: Workbench) -> dict[Target, dict[str, Any]]:
        return {Target.MYSQL: cls._mysql(workbench), Target.MONGO: cls._mongo(workbench)}

    @classmethod
    def _mysql(cls, workbench: Workbench) -> dict[str, Any]:
        with workbench.mysql.engine.connect() as connection:
            log_bin, sync_binlog, flush, pool, hostname = connection.execute(
                cls.MYSQL_VARIABLES
            ).one()
            status = {name: int(value) for name, value in connection.execute(cls.MYSQL_STATUS)}
        return {
            "durability": {
                "log_bin": bool(log_bin),
                "sync_binlog": int(sync_binlog),
                "innodb_flush_log_at_trx_commit": int(flush),
            },
            "buffer_pool_bytes": int(pool),
            "cpu_usec": DatabaseCpuMeter.container_usec(str(hostname)),
            "status": status,
        }

    @classmethod
    def _mongo(cls, workbench: Workbench) -> dict[str, Any]:
        client = workbench.mongo.client
        server = client.admin.command("serverStatus")
        wired_tiger = server["wiredTiger"]
        cache = wired_tiger["cache"]
        checkpoints = {**wired_tiger.get("transaction", {}), **wired_tiger.get("checkpoint", {})}
        return {
            "durability": client.write_concern.document,
            "uptime_s": int(server["uptime"]),
            "cpu_usec": DatabaseCpuMeter.container_usec(str(server["host"]).partition(":")[0]),
            "cache": {name: int(cache[name]) for name in cls.WIRED_TIGER_CACHE if name in cache},
            "checkpoints": {
                name: int(value)
                for name, value in checkpoints.items()
                if isinstance(value, int) and name in cls.CHECKPOINT_COUNTERS
            },
        }
