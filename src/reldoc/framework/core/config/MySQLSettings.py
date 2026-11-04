from __future__ import annotations

from pydantic import SecretStr
from pydantic_settings import BaseSettings
from sqlalchemy.engine import URL

from reldoc.framework.core.config.SettingsConfig import SettingsConfig


class MySQLSettings(BaseSettings):
    model_config = SettingsConfig.create("MYSQL_")

    host: str = "localhost"
    port: int = 3306
    database: str = "movies"
    user: str = "reldoc"
    password: SecretStr = SecretStr("")

    def url(self) -> URL:
        return URL.create(
            "mysql+mysqlconnector",
            username=self.user,
            password=self.password.get_secret_value(),
            host=self.host,
            port=self.port,
            database=self.database,
        )
