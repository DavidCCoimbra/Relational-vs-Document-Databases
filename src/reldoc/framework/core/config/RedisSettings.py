from __future__ import annotations

from pydantic import SecretStr
from pydantic_settings import BaseSettings

from reldoc.framework.core.config.SettingsConfig import SettingsConfig


class RedisSettings(BaseSettings):
    model_config = SettingsConfig.create("REDIS_")

    host: str = "localhost"
    port: int = 6379
    password: SecretStr = SecretStr("")
    db: int = 0
