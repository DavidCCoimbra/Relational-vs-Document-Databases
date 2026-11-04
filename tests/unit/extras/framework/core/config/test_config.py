from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.extras.framework.core.config.RedisSettings import RedisSettings

if TYPE_CHECKING:
    import pytest


# --- RedisSettings ----------------------------------------------------------


def test_redis_defaults() -> None:
    redis = RedisSettings()

    assert (redis.host, redis.port, redis.db) == ("localhost", 6379, 0)
    assert redis.password.get_secret_value() == ""


def test_redis_reads_its_own_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REDIS_DB", "3")
    monkeypatch.setenv("MYSQL_HOST", "not-for-redis")

    redis = RedisSettings()

    assert redis.db == 3
    assert redis.host == "localhost"
