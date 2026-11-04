from __future__ import annotations

from pydantic_settings import SettingsConfigDict


class SettingsConfig:
    @staticmethod
    def create(prefix: str) -> SettingsConfigDict:
        return SettingsConfigDict(
            env_prefix=prefix,
            env_file=".env",
            env_file_encoding="utf-8",
            env_ignore_empty=True,
            extra="ignore",
            frozen=True,
        )
