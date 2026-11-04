"""Unit tests: no store is reached. Engines and clients only connect on the first request."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.extras.framework.core.config.RedisSettings import RedisSettings
from reldoc.extras.framework.infrastructure.connections.RedisConnection import RedisConnection
from reldoc.framework.core.Project import Project

if TYPE_CHECKING:
    import pytest

# --- RedisConnection -----------------------------------------------------------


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
