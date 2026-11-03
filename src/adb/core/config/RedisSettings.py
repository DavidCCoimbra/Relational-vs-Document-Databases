from pydantic import SecretStr
from pydantic_settings import BaseSettings

from adb.core.config.config import config


class RedisSettings(BaseSettings):
    model_config = config("REDIS_")

    host: str = "localhost"
    port: int = 6379
    password: SecretStr = SecretStr("")
    db: int = 0
