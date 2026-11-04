"""Runs with the stack up (`docker compose up`): talks to the real MySQL, MongoDB and Redis."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text

from reldoc.framework.core.config.MySQLSettings import MySQLSettings
from reldoc.framework.core.config.RedisSettings import RedisSettings
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.infrastructure.connections.MongoConnection import MongoConnection
from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.framework.infrastructure.connections.RedisConnection import RedisConnection
from reldoc.framework.infrastructure.health.HealthCheckRunner import HealthCheckRunner
from reldoc.framework.infrastructure.health.MySQLHealthCheck import MySQLHealthCheck
from reldoc.framework.infrastructure.health.RedisHealthCheck import RedisHealthCheck

pytestmark = pytest.mark.integration

_UNUSED_PORT = 1


@pytest.fixture(scope="module")
def settings() -> Settings:
    return Settings.load()


def test_all_three_stores_are_healthy(settings: Settings) -> None:
    statuses = HealthCheckRunner(settings).run()

    unhealthy = {s.service: s.detail for s in statuses if not s.healthy}
    assert not unhealthy, unhealthy


def test_each_store_reports_its_version(settings: Settings) -> None:
    details = {s.service: s.detail for s in HealthCheckRunner(settings).run()}

    assert details["mysql"].startswith("MySQL 8.4")
    assert details["mongo"].startswith("MongoDB 8.2")
    assert details["redis"].startswith("Redis ")


def test_mongo_is_the_primary_of_the_configured_replica_set(settings: Settings) -> None:
    details = {s.service: s.detail for s in HealthCheckRunner(settings).run()}

    assert details["mongo"].endswith(f"replica set {settings.mongo.replica_set}")


def test_every_check_measures_a_real_latency(settings: Settings) -> None:
    for status in HealthCheckRunner(settings).run():
        assert 0 < status.latency_ms < 5_000, status


# --- a store that is down ---------------------------------------------------


def test_mysql_is_unhealthy_when_nothing_answers(settings: Settings) -> None:
    down = MySQLSettings(host=settings.mysql.host, port=_UNUSED_PORT)

    with MySQLConnection(down, pool_size=1) as engine:
        status = MySQLHealthCheck(engine).run()

    assert status.healthy is False
    assert "OperationalError" in status.detail


def test_redis_is_unhealthy_when_nothing_answers(settings: Settings) -> None:
    down = RedisSettings(host=settings.redis.host, port=_UNUSED_PORT)

    with RedisConnection(down) as client:
        status = RedisHealthCheck(client).run()

    assert status.healthy is False
    assert "ConnectionError" in status.detail


# --- the connections do real work -------------------------------------------


def test_mysql_runs_a_query(settings: Settings) -> None:
    with (
        MySQLConnection(settings.mysql, pool_size=1) as engine,
        engine.connect() as conn,
    ):
        assert conn.execute(text("SELECT 1")).scalar_one() == 1


def test_mysql_uses_the_configured_database(settings: Settings) -> None:
    with (
        MySQLConnection(settings.mysql, pool_size=1) as engine,
        engine.connect() as conn,
    ):
        assert conn.execute(text("SELECT DATABASE()")).scalar_one() == settings.mysql.database


def test_mongo_supports_transactions(settings: Settings) -> None:
    collection_name = f"it_{uuid.uuid4().hex}"

    with MongoConnection(settings.mongo, pool_size=1) as client:
        collection = client[settings.mongo.database][collection_name]
        try:
            collection.insert_one({"setup": True})
            with client.start_session() as session, session.start_transaction():
                collection.insert_one({"inside": True}, session=session)

            assert collection.count_documents({}) == 2
        finally:
            collection.drop()


def test_redis_stores_and_reads_a_value(settings: Settings) -> None:
    key = f"it:{uuid.uuid4().hex}"

    with RedisConnection(settings.redis) as client:
        try:
            client.set(key, "value", ex=60)

            assert client.get(key) == b"value"
        finally:
            client.delete(key)
