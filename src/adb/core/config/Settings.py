from __future__ import annotations

from dataclasses import dataclass
from typing import Self

from adb.core.config.AppSettings import AppSettings
from adb.core.config.MongoSettings import MongoSettings
from adb.core.config.MySQLSettings import MySQLSettings
from adb.core.config.RedisSettings import RedisSettings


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
