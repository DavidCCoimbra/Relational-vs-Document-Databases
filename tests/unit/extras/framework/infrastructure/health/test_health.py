"""Unit tests: the stores are replaced by mocks. The real ones are in tests/integration."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast
from unittest.mock import MagicMock

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from reldoc.extras.framework.infrastructure.health.RedisHealthCheck import RedisHealthCheck

if TYPE_CHECKING:
    from redis import Redis


# --- RedisHealthCheck ----------------------------------------------------------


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
