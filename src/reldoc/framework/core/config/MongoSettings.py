from __future__ import annotations

from pydantic import SecretStr
from pydantic_settings import BaseSettings

from reldoc.framework.core.config.SettingsConfig import SettingsConfig


class MongoSettings(BaseSettings):
    model_config = SettingsConfig.create("MONGO_")

    host: str = "localhost"
    port: int = 27017
    database: str = "movies"
    user: str = "reldoc"
    password: SecretStr = SecretStr("")
    replica_set: str = "rs0"
    auth_source: str = "admin"
    durable_writes: bool = True
