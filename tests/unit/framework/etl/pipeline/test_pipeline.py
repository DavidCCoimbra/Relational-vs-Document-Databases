from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, override

import pandas as pd
import pytest

from reldoc.framework.core.config.DataLevel import DataLevel
from reldoc.framework.core.config.Target import Target
from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.core.errors.QualityGateError import QualityGateError
from reldoc.framework.etl.contracts.IExtractor import IExtractor
from reldoc.framework.etl.contracts.ILoader import ILoader
from reldoc.framework.etl.contracts.ITransformer import ITransformer
from reldoc.framework.etl.contracts.RunContext import RunContext
from reldoc.framework.etl.manifest.RunStatus import RunStatus
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
from reldoc.framework.etl.pipeline.Pipeline import Pipeline
from reldoc.framework.etl.pipeline.PipelineStage import PipelineStage
from reldoc.framework.etl.quality.NotEmptyCheck import NotEmptyCheck
from reldoc.framework.etl.quality.QualityGate import QualityGate
from reldoc.framework.etl.quality.RowCountCheck import RowCountCheck

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from pathlib import Path

    from reldoc.framework.etl.contracts.TableSet import TableSet

NOW = datetime(2026, 11, 4, 12, tzinfo=UTC)


# --- fakes ------------------------------------------------------------------


class FakeExtractor(IExtractor):
    def __init__(self, source: str, tables: TableSet, inputs: Sequence[Path]) -> None:
        self._source = source
        self._tables = tables
        self._inputs = list(inputs)
        self.calls = 0

    @property
    @override
    def source(self) -> str:
        return self._source

    @property
    @override
    def inputs(self) -> Sequence[Path]:
        return self._inputs

    @override
    def extract(self) -> TableSet:
        self.calls += 1
        return self._tables


class DoubleRatingsTransformer(ITransformer):
    @property
    @override
    def name(self) -> str:
        return "double_ratings"

    @override
    def transform(self, tables: TableSet, context: RunContext) -> TableSet:
        ratings = tables["ratings"]
        return {**tables, "ratings": ratings.assign(rating=ratings["rating"] * 2)}


class FakeLoader(ILoader):
    def __init__(self, target: Target, log: list[str], *, wrong_counts: bool = False) -> None:
        self._target = target
        self._log = log
        self._wrong_counts = wrong_counts
        self.loaded: TableSet = {}

    @property
    @override
    def target(self) -> Target:
        return self._target

    @override
    def prepare(self, tables: TableSet) -> None:
        self.loaded = tables

    @override
    def load(self) -> Mapping[str, int]:
        self._log.append(self._target)
        return {name: len(df) for name, df in self.loaded.items()}

    @override
    def count(self) -> Mapping[str, int]:
        counts = {name: len(df) for name, df in self.loaded.items()}
        return {name: n + 1 for name, n in counts.items()} if self._wrong_counts else counts

    @override
    def expected_counts(self, tables: TableSet) -> Mapping[str, int]:
        return {name: len(df) for name, df in tables.items()}


# --- setup ------------------------------------------------------------------

MOVIES = pd.DataFrame({"movie_id": [1, 2]})
RATINGS = pd.DataFrame({"movie_id": [1, 2, 2], "rating": [1.0, 2.0, 3.0]})


@pytest.fixture
def raw_file(tmp_path: Path) -> Path:
    path = tmp_path / "raw.csv"
    path.write_text("movie_id\n1\n2\n", encoding="utf-8")
    return path


@pytest.fixture
def log() -> list[str]:
    return []


def make_pipeline(  # noqa: PLR0913 - test builder with defaults
    tmp_path: Path,
    raw_file: Path,
    log: list[str],
    *,
    extractors: Sequence[IExtractor] | None = None,
    loaders: Sequence[ILoader] | None = None,
    clean_checks: int = 3,
    code_version: str = "v1",
    **options: bool | int,
) -> Pipeline:
    return Pipeline(
        extractors=extractors
        or [FakeExtractor("tmdb", {"movies": MOVIES, "ratings": RATINGS}, [raw_file])],
        transformers=[DoubleRatingsTransformer()],
        raw_gate=QualityGate("raw", [NotEmptyCheck("movies")]),
        clean_gate=QualityGate("clean", [RowCountCheck("ratings", clean_checks)]),
        store=ParquetStore(tmp_path / "clean"),
        loaders=loaders or [FakeLoader(Target.MYSQL, log), FakeLoader(Target.MONGO, log)],
        manifests_dir=tmp_path / "manifests",
        context=RunContext(seed=42, level=DataLevel.BASE, code_version=code_version),
        clock=lambda: NOW,
        **options,  # type: ignore[arg-type]
    )


# --- a full run -------------------------------------------------------------


def test_a_full_run_succeeds_and_loads_every_target(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    manifest = make_pipeline(tmp_path, raw_file, log).run()

    assert manifest.status is RunStatus.SUCCEEDED
    assert manifest.stages == [PipelineStage.TRANSFORM, PipelineStage.LOAD]
    assert manifest.sources == ["tmdb"]
    assert manifest.transformers == ["double_ratings"]
    assert [g.gate for g in manifest.gates] == ["raw", "clean"]
    assert [a.name for a in manifest.artifacts] == ["movies", "ratings"]
    assert [load.target for load in manifest.loads] == [Target.MYSQL, Target.MONGO]


def test_the_loaders_get_the_transformed_tables_read_from_parquet(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    loader = FakeLoader(Target.MYSQL, log)

    make_pipeline(tmp_path, raw_file, log, loaders=[loader]).run()

    assert loader.loaded["ratings"]["rating"].tolist() == [2.0, 4.0, 6.0]
    assert str(loader.loaded["ratings"]["rating"].dtype).endswith("[pyarrow]")


def test_the_inputs_are_recorded_with_their_hash(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    manifest = make_pipeline(tmp_path, raw_file, log).run()

    assert [(i.source, i.path) for i in manifest.inputs] == [("tmdb", str(raw_file))]
    assert len(manifest.inputs[0].sha256) == 64


def test_the_manifest_is_written_to_disk(tmp_path: Path, raw_file: Path, log: list[str]) -> None:
    manifest = make_pipeline(tmp_path, raw_file, log).run()

    saved = json.loads((tmp_path / "manifests" / f"{manifest.run_id}.json").read_text("utf-8"))
    assert saved["status"] == "succeeded"
    assert manifest.run_id.startswith("20261104T120000Z-")


# --- running one stage ------------------------------------------------------


def test_only_transform_writes_parquet_without_loading(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    manifest = make_pipeline(tmp_path, raw_file, log).run([PipelineStage.TRANSFORM])

    assert manifest.loads == []
    assert log == []
    assert ParquetStore(tmp_path / "clean").names() == ["movies", "ratings"]


def test_only_load_uses_the_parquet_on_disk_without_extracting(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    make_pipeline(tmp_path, raw_file, log).run([PipelineStage.TRANSFORM])
    extractor = FakeExtractor("tmdb", {}, [raw_file])

    manifest = make_pipeline(tmp_path, raw_file, log, extractors=[extractor]).run(
        [PipelineStage.LOAD]
    )

    assert extractor.calls == 0
    assert [a.name for a in manifest.artifacts] == ["movies", "ratings"]
    assert len(manifest.loads) == 2


# --- failures ---------------------------------------------------------------


def test_a_failing_gate_stops_the_run_but_the_manifest_is_written(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    pipeline = make_pipeline(tmp_path, raw_file, log, clean_checks=99)

    with pytest.raises(QualityGateError):
        pipeline.run()

    [path] = (tmp_path / "manifests").glob("*.json")
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["status"] == "failed"
    assert saved["error"].startswith("QualityGateError")
    assert log == []


def test_two_sources_with_the_same_table_are_rejected(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    extractors = [
        FakeExtractor("tmdb", {"movies": MOVIES, "ratings": RATINGS}, [raw_file]),
        FakeExtractor("movielens", {"movies": MOVIES}, []),
    ]

    with pytest.raises(PipelineError, match="repeats tables already extracted"):
        make_pipeline(tmp_path, raw_file, log, extractors=extractors).run()


def test_wrong_counts_after_a_load_fail_the_run(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    loaders = [FakeLoader(Target.MYSQL, log, wrong_counts=True)]

    with pytest.raises(PipelineError, match="wrong counts in 'mysql'"):
        make_pipeline(tmp_path, raw_file, log, loaders=loaders).run()


# --- load order -------------------------------------------------------------


def test_each_round_rotates_which_target_loads_first(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    make_pipeline(tmp_path, raw_file, log, load_rounds=3).run()

    assert log == ["mysql", "mongo", "mongo", "mysql", "mysql", "mongo"]


def test_concurrent_loads_are_flagged_and_listed_in_target_order(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    loaders = [FakeLoader(Target.MONGO, log), FakeLoader(Target.MYSQL, log)]

    manifest = make_pipeline(tmp_path, raw_file, log, loaders=loaders, concurrent_loads=True).run()

    assert manifest.concurrent_loads is True
    assert [load.target for load in manifest.loads] == [Target.MYSQL, Target.MONGO]


# --- reusing the Parquet ----------------------------------------------------


def test_the_parquet_is_reused_when_code_seed_level_and_inputs_match(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    make_pipeline(tmp_path, raw_file, log).run([PipelineStage.TRANSFORM])
    extractor = FakeExtractor("tmdb", {}, [raw_file])

    manifest = make_pipeline(
        tmp_path, raw_file, log, extractors=[extractor], reuse_parquet=True
    ).run()

    assert manifest.reused_parquet is True
    assert extractor.calls == 0


def test_the_parquet_is_not_reused_when_an_input_changes(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    make_pipeline(tmp_path, raw_file, log).run([PipelineStage.TRANSFORM])
    raw_file.write_text("movie_id\n1\n2\n3\n", encoding="utf-8")

    manifest = make_pipeline(tmp_path, raw_file, log, reuse_parquet=True).run()

    assert manifest.reused_parquet is False


def test_an_unknown_code_version_never_reuses_the_parquet(
    tmp_path: Path, raw_file: Path, log: list[str]
) -> None:
    unknown = "unknown"
    make_pipeline(tmp_path, raw_file, log, code_version=unknown).run([PipelineStage.TRANSFORM])

    manifest = make_pipeline(
        tmp_path, raw_file, log, code_version=unknown, reuse_parquet=True
    ).run()

    assert manifest.reused_parquet is False


def test_stage_all_is_transform_then_load() -> None:
    assert PipelineStage.all() == (PipelineStage.TRANSFORM, PipelineStage.LOAD)
