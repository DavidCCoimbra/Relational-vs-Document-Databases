from __future__ import annotations

from typing import TYPE_CHECKING

from redis.exceptions import RedisError

from reldoc.framework.infrastructure.health.abstracts.HealthCheckBase import HealthCheckBase

if TYPE_CHECKING:
    from redis import Redis


class RedisHealthCheck(HealthCheckBase):
    service = "redis"
    failures = (RedisError, OSError)

    def __init__(self, client: Redis) -> None:
        self._client = client

    def probe(self) -> str:
        self._client.ping()  # pyright: ignore[reportUnknownMemberType]
        info = self._client.info("server")  # pyright: ignore[reportUnknownMemberType]
        return f"Redis {info['redis_version']}"
