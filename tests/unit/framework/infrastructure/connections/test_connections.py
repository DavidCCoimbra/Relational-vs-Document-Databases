"""Unit tests: no store is reached. Engines and clients only connect on the first request."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

from reldoc.framework.core.config.MongoSettings import MongoSettings
from reldoc.framework.core.config.MySQLSettings import MySQLSettings
from reldoc.framework.core.config.RedisSettings import RedisSettings
from reldoc.framework.core.Project import Project
from reldoc.framework.infrastructure.connections.ConnectionBase import ConnectionBase
from reldoc.framework.infrastructure.connections.MongoConnection import MongoConnection
from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.framework.infrastructure.connections.RedisConnection import RedisConnection

if TYPE_CHECKING:
    from sqlalchemy.engine import URL, Engine

POOL_SIZE = 7


# --- ConnectionBase (base) --------------------------------------------------


class FakeConnection(ConnectionBase[object]):
    """Counts how many clients it creates and which ones it releases."""

    def __init__(self) -> None:
        super().__init__()
        self.opened = 0
        self.closed: list[object] = []

    def _open(self) -> object:
        self.opened += 1
        return object()

    def _close(self, resource: object) -> None:
        self.closed.append(resource)


def test_nothing_is_created_until_open() -> None:
    conn = FakeConnection()

    assert conn.opened == 0


def test_open_creates_the_client_once_and_reuses_it() -> None:
    conn = FakeConnection()

    first = conn.open()
    second = conn.open()

    assert first is second
    assert conn.opened == 1


def test_close_releases_the_client_that_was_opened() -> None:
    conn = FakeConnection()
    client = conn.open()

    conn.close()

    assert conn.closed == [client]


def test_close_is_safe_to_call_twice_or_before_open() -> None:
    conn = FakeConnection()
    conn.close()
    conn.open()
    conn.close()
    conn.close()

    assert len(conn.closed) == 1


def test_open_after_close_creates_a_new_client() -> None:
    conn = FakeConnection()
    first = conn.open()
    conn.close()

    second = conn.open()

    assert second is not first
    assert conn.opened == 2


def test_with_gives_the_client_and_closes_it_at_the_end() -> None:
    conn = FakeConnection()

    with conn as client:
        assert conn.closed == []

    assert conn.closed == [client]


def test_with_closes_the_client_even_when_the_block_fails() -> None:
    conn = FakeConnection()

    with pytest.raises(RuntimeError), conn:
        raise RuntimeError

    assert len(conn.closed) == 1


def test_the_base_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        ConnectionBase()  # type: ignore[abstract]


# --- MySQLConnection --------------------------------------------------------


def test_both_databases_have_the_same_connection_limit() -> None:
    with (
        MySQLConnection(MySQLSettings(), pool_size=POOL_SIZE) as engine,
        MongoConnection(MongoSettings(), pool_size=POOL_SIZE) as client,
    ):
        assert isinstance(engine.pool, QueuePool)
        assert engine.pool.size() == POOL_SIZE
        assert client.options.pool_options.max_pool_size == POOL_SIZE


def test_mysql_connects_with_the_settings_url() -> None:
    settings = MySQLSettings(host="db", port=3307, database="test", user="me")

    with MySQLConnection(settings, pool_size=POOL_SIZE) as engine:
        assert engine.url.drivername == "mysql+mysqlconnector"
        assert (engine.url.host, engine.url.port, engine.url.database) == ("db", 3307, "test")
        assert engine.url.username == "me"


@pytest.fixture
def engine_kwargs(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Records the options MySQLConnection passes to SQLAlchemy's create_engine."""
    captured: dict[str, Any] = {}

    def spy(url: URL, **kwargs: Any) -> Engine:
        captured.update(kwargs)
        return create_engine(url, **kwargs)

    monkeypatch.setattr(
        "reldoc.framework.infrastructure.connections.MySQLConnection.create_engine", spy
    )
    return captured


def test_mysql_rolls_back_on_return_by_default(engine_kwargs: dict[str, Any]) -> None:
    MySQLConnection(MySQLSettings(), pool_size=POOL_SIZE).open().dispose()

    assert engine_kwargs["pool_reset_on_return"] == "rollback"


def test_explicit_transactions_skip_the_rollback_on_return(engine_kwargs: dict[str, Any]) -> None:
    conn = MySQLConnection(MySQLSettings(), pool_size=POOL_SIZE, explicit_transactions=True)
    conn.open().dispose()

    assert engine_kwargs["pool_reset_on_return"] is None


def test_the_read_engine_avoids_a_rollback_on_every_return(engine_kwargs: dict[str, Any]) -> None:
    with MySQLConnection(MySQLSettings(), pool_size=POOL_SIZE, autocommit=True) as engine:
        assert engine.dialect.skip_autocommit_rollback is True

    assert engine_kwargs["isolation_level"] == "AUTOCOMMIT"
    assert "pool_reset_on_return" not in engine_kwargs


def test_mysql_close_disposes_the_pool(monkeypatch: pytest.MonkeyPatch) -> None:
    conn = MySQLConnection(MySQLSettings(), pool_size=POOL_SIZE)
    engine = conn.open()
    disposed: list[bool] = []
    monkeypatch.setattr(engine, "dispose", lambda: disposed.append(True))

    conn.close()

    assert disposed == [True]


def test_every_connection_shares_the_same_metadata() -> None:
    assert MySQLConnection.metadata is MySQLConnection.metadata
    assert (
        MySQLConnection(MySQLSettings(), pool_size=1).metadata
        is MySQLConnection(MySQLSettings(), pool_size=2).metadata
    )


# --- MongoConnection --------------------------------------------------------


def test_mongo_write_concern_is_explicit() -> None:
    with MongoConnection(MongoSettings(), pool_size=POOL_SIZE) as client:
        assert client.write_concern.document == {"w": "majority", "j": True}


def test_mongo_durability_can_be_relaxed_to_measure_its_cost() -> None:
    settings = MongoSettings(durable_writes=False)

    with MongoConnection(settings, pool_size=POOL_SIZE) as client:
        assert client.write_concern.document == {"w": 1, "j": False}


def test_mongo_joins_the_replica_set_with_the_settings_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mongo_client = MagicMock()
    monkeypatch.setattr(
        "reldoc.framework.infrastructure.connections.MongoConnection.MongoClient", mongo_client
    )
    settings = MongoSettings(replica_set="rs9", auth_source="other", user="me", password="pw")  # type: ignore[arg-type]

    MongoConnection(settings, pool_size=POOL_SIZE).open()

    kwargs = mongo_client.call_args.kwargs
    assert kwargs["replicaSet"] == "rs9"
    assert kwargs["authSource"] == "other"
    assert (kwargs["username"], kwargs["password"]) == ("me", "pw")
    assert kwargs["appname"] == Project.NAME


def test_mongo_close_closes_the_client(monkeypatch: pytest.MonkeyPatch) -> None:
    conn = MongoConnection(MongoSettings(), pool_size=POOL_SIZE)
    client = conn.open()
    closed: list[bool] = []
    original_close = client.close

    def spy_close() -> None:
        closed.append(True)
        original_close()

    monkeypatch.setattr(client, "close", spy_close)

    conn.close()

    assert closed == [True]


# --- RedisConnection --------------------------------------------------------


def test_redis_uses_the_settings() -> None:
    settings = RedisSettings(host="cache", port=6380, db=2)

    with RedisConnection(settings) as client:
        kwargs = client.connection_pool.connection_kwargs
        assert (kwargs["host"], kwargs["port"], kwargs["db"]) == ("cache", 6380, 2)
        assert kwargs["client_name"] == Project.NAME


def test_redis_sends_no_password_when_it_is_empty() -> None:
    with RedisConnection(RedisSettings()) as client:
        assert client.connection_pool.connection_kwargs["password"] is None


def test_redis_sends_the_password_when_there_is_one() -> None:
    settings = RedisSettings(password="s3cret")  # type: ignore[arg-type]

    with RedisConnection(settings) as client:
        assert client.connection_pool.connection_kwargs["password"] == "s3cret"


def test_redis_close_closes_the_client(monkeypatch: pytest.MonkeyPatch) -> None:
    conn = RedisConnection(RedisSettings())
    client = conn.open()
    closed: list[bool] = []
    monkeypatch.setattr(client, "close", lambda: closed.append(True))

    conn.close()

    assert closed == [True]
