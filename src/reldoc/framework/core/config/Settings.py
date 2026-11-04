from __future__ import annotations

from dataclasses import dataclass
from typing import Self

from reldoc.framework.core.config.AppSettings import AppSettings
from reldoc.framework.core.config.MongoSettings import MongoSettings
from reldoc.framework.core.config.MySQLSettings import MySQLSettings
from reldoc.framework.core.config.RedisSettings import RedisSettings


@dataclass(frozen=True, slots=True)
class Settings:
    mysql: MySQLSettings
    mongo: MongoSettings
    redis: RedisSettings
    app: AppSettings

    @classmethod
    def load(cls) -> Self:
        return cls(
            mysql=MySQLSettings(),
            mongo=MongoSettings(),
            redis=RedisSettings(),
            app=AppSettings(),
        )
