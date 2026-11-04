from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING

import pandas as pd
import pytest

from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.etl.parquet.FileHash import FileHash
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore

if TYPE_CHECKING:
    from pathlib import Path

TABLES = {
    "movies": pd.DataFrame({"movie_id": [1, 2], "title": ["A", "B"]}),
    "ratings": pd.DataFrame({"movie_id": [1, 1, 2], "rating": [4.0, 3.5, 5.0]}),
}


@pytest.fixture
def store(tmp_path: Path) -> ParquetStore:
    return ParquetStore(tmp_path / "clean")


def test_file_hash_is_the_sha256_of_the_content(tmp_path: Path) -> None:
    path = tmp_path / "file.bin"
    path.write_bytes(b"x" * (FileHash.CHUNK_BYTES + 10))

    assert FileHash.sha256(path) == hashlib.sha256(path.read_bytes()).hexdigest()


def test_what_is_written_is_read_back(store: ParquetStore) -> None:
    store.write(TABLES)

    read = store.read()

    assert sorted(read) == ["movies", "ratings"]
    assert read["movies"]["title"].tolist() == ["A", "B"]
    assert len(read["ratings"]) == 3


def test_write_returns_the_evidence_of_each_file(store: ParquetStore) -> None:
    stored = store.write(TABLES)

    assert [s.name for s in stored] == ["movies", "ratings"]
    assert [s.rows for s in stored] == [2, 3]
    for item in stored:
        assert item.path == store.path_of(item.name)
        assert item.sha256 == FileHash.sha256(item.path)


def test_write_replaces_the_whole_set(store: ParquetStore) -> None:
    store.write(TABLES)

    store.write({"movies": TABLES["movies"]})

    assert store.names() == ["movies"]


def test_no_staging_directory_is_left_behind(store: ParquetStore) -> None:
    store.write(TABLES)

    assert [p.name for p in store.directory.parent.iterdir()] == ["clean"]


def test_the_stamp_says_what_produced_the_set(store: ParquetStore) -> None:
    assert store.stamp() is None

    store.write(TABLES, stamp={"seed": 42, "level": "100k"})

    assert store.stamp() == {"seed": 42, "level": "100k"}


def test_describe_gives_the_same_evidence_as_write(store: ParquetStore) -> None:
    written = store.write(TABLES)

    assert store.describe(TABLES) == written


def test_reading_only_some_tables(store: ParquetStore) -> None:
    store.write(TABLES)

    assert list(store.read(["ratings"])) == ["ratings"]


def test_reading_an_empty_set_says_to_run_the_transform_first(store: ParquetStore) -> None:
    store.directory.mkdir(parents=True)

    with pytest.raises(PipelineError, match="run the transform stage first"):
        store.read()
