"""Runs with Redis up (`docker compose up redis`): talks to the real Redis."""

from __future__ import annotations

import uuid

import pytest

from reldoc.extras.framework.core.config.RedisSettings import RedisSettings
from reldoc.extras.framework.infrastructure.connections.RedisConnection import RedisConnection
from reldoc.extras.framework.infrastructure.health.RedisHealthCheck import RedisHealthCheck

pytestmark = pytest.mark.integration

_UNUSED_PORT = 1

# --- Redis ---------------------------------------------------------------------


def test_redis_is_unhealthy_when_nothing_answers() -> None:
    down = RedisSettings(port=_UNUSED_PORT)

    with RedisConnection(down) as client:
        status = RedisHealthCheck(client).run()

    assert status.healthy is False
    assert "ConnectionError" in status.detail


def test_redis_stores_and_reads_a_value() -> None:
    key = f"it:{uuid.uuid4().hex}"

    with RedisConnection(RedisSettings()) as client:
        if not RedisHealthCheck(client).run().healthy:
            pytest.skip("Redis is an extra: start it with `make up-redis`")
        try:
            client.set(key, "value", ex=60)

            assert client.get(key) == b"value"
        finally:
            client.delete(key)
