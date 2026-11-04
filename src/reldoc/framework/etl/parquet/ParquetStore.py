from __future__ import annotations

import json
import shutil
from typing import TYPE_CHECKING, ClassVar

import pandas as pd

from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.etl.parquet.FileHash import FileHash
from reldoc.framework.etl.parquet.StoredTableDto import StoredTableDto

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping
    from pathlib import Path

    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.parquet.Compression import Compression


class ParquetStore:
    """A directory with one Parquet file per table: the intermediate set."""

    SUFFIX: ClassVar[str] = ".parquet"
    STAMP_FILE: ClassVar[str] = "set.json"

    def __init__(self, directory: Path, *, compression: Compression = "zstd") -> None:
        self.directory = directory
        self.compression = compression

    def path_of(self, name: str) -> Path:
        return self.directory / f"{name}{self.SUFFIX}"

    def write(
        self, tables: TableSet, *, stamp: Mapping[str, object] | None = None
    ) -> list[StoredTableDto]:
        """Replaces the whole set, or nothing: no tables from earlier runs are left behind.

        Writes to a temporary directory first, so a failure halfway leaves the previous set intact.
        The optional `stamp` says what produced the set (level, seed, code version, inputs), so a
        later run can tell whether the set is the one it would produce.
        """
        staging = self.directory.with_name(f".{self.directory.name}.tmp")
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True)
        stored: list[StoredTableDto] = []
        for name, df in sorted(tables.items()):
            staged = staging / self.path_of(name).name
            df.to_parquet(staged, engine="pyarrow", compression=self.compression, index=False)
            stored.append(
                StoredTableDto(name, self.path_of(name), len(df), FileHash.sha256(staged))
            )
        if stamp is not None:
            (staging / self.STAMP_FILE).write_text(json.dumps(stamp, indent=2), encoding="utf-8")
        shutil.rmtree(self.directory, ignore_errors=True)
        staging.rename(self.directory)
        return stored

    def stamp(self) -> dict[str, object] | None:
        """What produced the set on disk, if the set says."""
        path = self.directory / self.STAMP_FILE
        if not path.exists():
            return None
        loaded: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))
        return loaded

    def describe(self, tables: TableSet) -> list[StoredTableDto]:
        """The same evidence as `write`, for a load that uses an already existing set."""
        return [
            StoredTableDto(name, self.path_of(name), len(df), FileHash.sha256(self.path_of(name)))
            for name, df in sorted(tables.items())
        ]

    def names(self) -> list[str]:
        return sorted(p.stem for p in self.directory.glob(f"*{self.SUFFIX}"))

    def read(self, names: Iterable[str] | None = None) -> dict[str, pd.DataFrame]:
        wanted = list(names) if names is not None else self.names()
        if not wanted:
            msg = f"no Parquet files in {self.directory}: run the transform stage first"
            raise PipelineError(msg)
        return {
            name: pd.read_parquet(self.path_of(name), engine="pyarrow", dtype_backend="pyarrow")
            for name in wanted
        }
