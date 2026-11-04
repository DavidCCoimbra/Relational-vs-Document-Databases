"""Unit tests: the stores are replaced by mocks. The real ones are in tests/integration."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import MagicMock

import pytest
from pymongo.errors import ServerSelectionTimeoutError
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.exc import OperationalError

from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.infrastructure.connections.ConnectionBase import ConnectionBase
from reldoc.framework.infrastructure.health.HealthCheckBase import HealthCheckBase
from reldoc.framework.infrastructure.health.HealthCheckRunner import HealthCheckRunner
from reldoc.framework.infrastructure.health.HealthCheckStatusDto import HealthCheckStatusDto
from reldoc.framework.infrastructure.health.MongoHealthCheck import MongoHealthCheck
from reldoc.framework.infrastructure.health.MySQLHealthCheck import MySQLHealthCheck
from reldoc.framework.infrastructure.health.RedisHealthCheck import RedisHealthCheck

if TYPE_CHECKING:
    from collections.abc import Callable

    from pymongo import MongoClient
    from redis import Redis
    from sqlalchemy.engine import Engine

_CLOCK = "reldoc.framework.core.bench.Stopwatch.perf_counter_ns"


def fake_clock(*readings: int) -> Callable[[], int]:
    values = iter(readings)
    return lambda: next(values)


class FakeCheck(HealthCheckBase):
    service = "fake"
    failures = (OSError,)

    def __init__(self, probe: Callable[[], str]) -> None:
        self._probe = probe

    def probe(self) -> str:
        return self._probe()


def fail(error: Exception) -> Callable[[], str]:
    def probe() -> str:
        raise error

    return probe


# --- HealthCheckBase.run ----------------------------------------------------


def test_a_probe_that_answers_is_healthy() -> None:
    status = FakeCheck(lambda: "v1.0").run()

    assert status.service == "fake"
    assert status.healthy is True
    assert status.detail == "v1.0"


def test_a_probe_that_fails_is_unhealthy_with_the_error_as_detail() -> None:
    status = FakeCheck(fail(ConnectionError("refused"))).run()

    assert status.healthy is False
    assert status.detail == "ConnectionError: refused"


def test_an_error_outside_the_failures_is_a_bug_and_is_raised() -> None:
    with pytest.raises(KeyError):
        FakeCheck(fail(KeyError("version"))).run()


def test_run_measures_the_latency_of_the_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_CLOCK, fake_clock(0, 12_500_000))

    status = FakeCheck(lambda: "ok").run()

    assert status.latency_ms == 12.5


def test_the_latency_is_measured_even_when_the_probe_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_CLOCK, fake_clock(0, 3_000_000))

    status = FakeCheck(fail(TimeoutError())).run()

    assert status.latency_ms == 3.0


def test_the_base_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        HealthCheckBase()  # type: ignore[abstract]


# --- HealthCheckStatusDto ---------------------------------------------------


def test_a_status_cannot_be_changed() -> None:
    status = HealthCheckStatusDto("mysql", True, "MySQL 8.4", 1.0)  # noqa: FBT003

    with pytest.raises(dataclasses.FrozenInstanceError):
        status.healthy = False  # type: ignore[misc]


# --- MySQLHealthCheck -------------------------------------------------------


def mysql_engine(version: str) -> MagicMock:
    engine = MagicMock()
    conn = engine.connect.return_value.__enter__.return_value
    conn.execute.return_value.scalar_one.return_value = version
    return engine


def test_mysql_reports_the_server_version() -> None:
    engine = mysql_engine("8.4.13")

    status = MySQLHealthCheck(cast("Engine", engine)).run()

    assert status.service == "mysql"
    assert status.healthy is True
    assert status.detail == "MySQL 8.4.13"


def test_mysql_asks_for_the_version_and_returns_the_connection() -> None:
    engine = mysql_engine("8.4.13")

    MySQLHealthCheck(cast("Engine", engine)).run()

    conn = engine.connect.return_value.__enter__.return_value
    (query,), _ = conn.execute.call_args
    assert str(query) == "SELECT VERSION()"
    engine.connect.return_value.__exit__.assert_called_once()


def test_mysql_is_unhealthy_when_it_cannot_connect() -> None:
    engine = MagicMock()
    engine.connect.side_effect = OperationalError("SELECT VERSION()", {}, Exception("refused"))

    status = MySQLHealthCheck(cast("Engine", engine)).run()

    assert status.healthy is False
    assert status.detail.startswith("OperationalError")


# --- MongoHealthCheck -------------------------------------------------------


def mongo_client(hello: dict[str, Any], version: str = "8.2.12") -> MagicMock:
    client = MagicMock()
    client.admin.command.return_value = hello
    client.server_info.return_value = {"version": version}
    return client


def test_mongo_reports_the_version_and_the_replica_set() -> None:
    client = mongo_client({"isWritablePrimary": True, "setName": "rs0"})

    status = MongoHealthCheck(cast("MongoClient[Any]", client)).run()

    assert status.service == "mongo"
    assert status.healthy is True
    assert status.detail == "MongoDB 8.2.12, replica set rs0"
    client.admin.command.assert_called_once_with("hello")


def test_mongo_is_unhealthy_when_the_node_is_not_the_primary() -> None:
    client = mongo_client({"isWritablePrimary": False, "setName": "rs0"})

    status = MongoHealthCheck(cast("MongoClient[Any]", client)).run()

    assert status.healthy is False
    assert status.detail.startswith("ServiceUnavailableError")
    assert "not the replica set primary" in status.detail
    client.server_info.assert_not_called()


def test_mongo_is_unhealthy_when_the_replica_set_is_not_initialised() -> None:
    client = mongo_client({})

    status = MongoHealthCheck(cast("MongoClient[Any]", client)).run()

    assert status.healthy is False


def test_mongo_is_unhealthy_when_no_server_answers() -> None:
    client = MagicMock()
    client.admin.command.side_effect = ServerSelectionTimeoutError("no servers found")

    status = MongoHealthCheck(cast("MongoClient[Any]", client)).run()

    assert status.healthy is False
    assert status.detail.startswith("ServerSelectionTimeoutError")


# --- RedisHealthCheck -------------------------------------------------------


def test_redis_reports_the_server_version() -> None:
    client = MagicMock()
    client.info.return_value = {"redis_version": "8.2.1"}

    status = RedisHealthCheck(cast("Redis", client)).run()

    assert status.service == "redis"
    assert status.healthy is True
    assert status.detail == "Redis 8.2.1"
    client.ping.assert_called_once_with()
    client.info.assert_called_once_with("server")


def test_redis_is_unhealthy_when_ping_fails() -> None:
    client = MagicMock()
    client.ping.side_effect = RedisConnectionError("Connection refused")

    status = RedisHealthCheck(cast("Redis", client)).run()

    assert status.healthy is False
    assert status.detail == "ConnectionError: Connection refused"


def test_redis_crashes_when_the_answer_has_an_unexpected_shape() -> None:
    client = MagicMock()
    client.info.return_value = {}

    with pytest.raises(KeyError):
        RedisHealthCheck(cast("Redis", client)).run()


# --- HealthCheckRunner ------------------------------------------------------


@pytest.fixture
def probes(monkeypatch: pytest.MonkeyPatch) -> dict[str, Callable[[], str]]:
    """Replaces each real probe with one the test controls; no store is reached."""
    answers: dict[str, Callable[[], str]] = {
        "mysql": lambda: "MySQL 8.4",
        "mongo": lambda: "MongoDB 8.2",
        "redis": lambda: "Redis 8.2",
    }
    for check in (MySQLHealthCheck, MongoHealthCheck, RedisHealthCheck):
        service = check.service
        monkeypatch.setattr(check, "probe", lambda _self, s=service: answers[s]())
    return answers


@pytest.fixture
def closed(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Records the class of every connection that is closed."""
    names: list[str] = []
    original = ConnectionBase.close

    def spy(self: ConnectionBase[Any]) -> None:
        names.append(type(self).__name__)
        original(self)

    monkeypatch.setattr(ConnectionBase, "close", spy)
    return names


@pytest.mark.usefixtures("probes", "closed")
def test_runner_reports_the_three_stores_in_order() -> None:
    statuses = HealthCheckRunner(Settings.load()).run()

    assert [s.service for s in statuses] == ["mysql", "mongo", "redis"]
    assert all(s.healthy for s in statuses)


def test_runner_keeps_going_when_one_store_is_down(
    probes: dict[str, Callable[[], str]],
) -> None:
    probes["mongo"] = fail(ServerSelectionTimeoutError("no primary"))

    statuses = {s.service: s for s in HealthCheckRunner(Settings.load()).run()}

    assert statuses["mysql"].healthy is True
    assert statuses["mongo"].healthy is False
    assert statuses["redis"].healthy is True


@pytest.mark.usefixtures("probes")
def test_runner_closes_every_connection(closed: list[str]) -> None:
    HealthCheckRunner(Settings.load()).run()

    assert sorted(closed) == ["MongoConnection", "MySQLConnection", "RedisConnection"]


def test_runner_closes_every_connection_even_when_a_check_crashes(
    monkeypatch: pytest.MonkeyPatch, closed: list[str]
) -> None:
    def crash(_self: HealthCheckBase) -> HealthCheckStatusDto:
        raise RuntimeError

    monkeypatch.setattr(HealthCheckBase, "run", crash)

    with pytest.raises(RuntimeError):
        HealthCheckRunner(Settings.load()).run()

    assert sorted(closed) == ["MongoConnection", "MySQLConnection", "RedisConnection"]
