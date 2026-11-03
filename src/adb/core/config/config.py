from __future__ import annotations

from typing import Literal

from pydantic_settings import SettingsConfigDict

type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]
DEFAULT_PARALLEL_WORKERS = 4
UNKNOWN_VERSION = "unknown"


def config(prefix: str) -> SettingsConfigDict:
    return SettingsConfigDict(
        env_prefix=prefix,
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
    )
