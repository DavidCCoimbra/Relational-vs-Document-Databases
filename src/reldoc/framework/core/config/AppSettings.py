from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from pydantic import Field
from pydantic_settings import BaseSettings

from reldoc.framework.core.config.enums.DataLevel import DataLevel
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.SettingsConfig import SettingsConfig
from reldoc.framework.core.logs.enums.LogLevel import LogLevel


class AppSettings(BaseSettings):
    model_config = SettingsConfig.create("RELDOC_")

    DEFAULT_PARALLEL_WORKERS: ClassVar[int] = 4
    UNKNOWN_VERSION: ClassVar[str] = "unknown"

    data_dir: Path = Path("data")
    sample_seed: int = 42
    workload_seed: int = 42
    log_level: LogLevel = LogLevel.INFO
    level: DataLevel = DataLevel.BASE
    pool_size: int = Field(20, ge=1)
    mysql_batch_size: int = Field(25_000, ge=1)
    mongo_batch_size: int = Field(50_000, ge=1)
    mysql_parallel_batch_size: int = Field(10_000, ge=1)
    mongo_parallel_batch_size: int = Field(5_000, ge=1)
    workers: int = Field(1, ge=1)
    code_version: str = UNKNOWN_VERSION
    monitoring: bool = False
    pushgateway: str = "pushgateway:9091"
    traces: str = "http://jaeger:4318/v1/traces"
    session: str = ""

    def batch_size(self, target: Target, workers: int) -> int:
        sizes = {
            (Target.MYSQL, True): self.mysql_batch_size,
            (Target.MONGO, True): self.mongo_batch_size,
            (Target.MYSQL, False): self.mysql_parallel_batch_size,
            (Target.MONGO, False): self.mongo_parallel_batch_size,
        }

        return sizes[target, workers == 1]

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def clean_dir(self) -> Path:
        return self.data_dir / "clean" / f"{self.level}-s{self.sample_seed}"

    @property
    def manifests_dir(self) -> Path:
        return self.data_dir / "manifests"

    @property
    def results_dir(self) -> Path:
        return self.data_dir / "results"
