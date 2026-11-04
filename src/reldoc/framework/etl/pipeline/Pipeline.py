"""ETL pipeline orchestration.

    extract (per source) -> raw gate -> transform (in chain) -> clean gate -> Parquet
                                                                                |
                                       fan-out load: MySQL, MongoDB  <----------+

The stages can run in isolation: `TRANSFORM` produces the Parquet; `LOAD` reads the existing one.
"""

from __future__ import annotations

import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from reldoc.framework.core.bench.Stopwatch import Stopwatch
from reldoc.framework.core.config.AppSettings import AppSettings
from reldoc.framework.core.config.Target import Target
from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.etl.manifest.InputFileDto import InputFileDto
from reldoc.framework.etl.manifest.LoadRecordDto import LoadRecordDto
from reldoc.framework.etl.manifest.RunManifest import RunManifest
from reldoc.framework.etl.manifest.RunStatus import RunStatus
from reldoc.framework.etl.parquet.FileHash import FileHash
from reldoc.framework.etl.pipeline.PipelineStage import PipelineStage

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Sequence
    from pathlib import Path

    import pandas as pd

    from reldoc.framework.etl.contracts.IExtractor import IExtractor
    from reldoc.framework.etl.contracts.ILoader import ILoader
    from reldoc.framework.etl.contracts.ITransformer import ITransformer
    from reldoc.framework.etl.contracts.RunContext import RunContext
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
    from reldoc.framework.etl.quality.QualityGate import QualityGate

logger = logging.getLogger(__name__)


class Pipeline:
    def __init__(  # noqa: PLR0913 - injected dependencies, all keyword-only
        self,
        *,
        extractors: Sequence[IExtractor],
        transformers: Sequence[ITransformer],
        raw_gate: QualityGate,
        clean_gate: QualityGate,
        store: ParquetStore,
        loaders: Sequence[ILoader],
        manifests_dir: Path,
        context: RunContext,
        load_rounds: int = 1,
        reuse_parquet: bool = False,
        concurrent_loads: bool = False,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._extractors = list(extractors)
        self._transformers = list(transformers)
        self._raw_gate = raw_gate
        self._clean_gate = clean_gate
        self._store = store
        self._loaders = list(loaders)
        self._manifests_dir = manifests_dir
        self._context = context
        self._load_rounds = load_rounds
        self._reuse_parquet = reuse_parquet
        self._concurrent_loads = concurrent_loads
        self._clock = clock or self._utc_now

    def run(self, stages: Collection[PipelineStage] = PipelineStage.all()) -> RunManifest:
        """Runs the stages. The manifest is always written, also when the run fails."""
        started = self._clock()
        manifest = RunManifest(
            run_id=f"{started:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}",
            started_at=started,
            seed=self._context.seed,
            level=self._context.level,
            code_version=self._context.code_version,
            workers=self._context.workers,
            batch_sizes=self._context.batch_sizes,
            stages=[stage for stage in PipelineStage.all() if stage in stages],
        )
        logger.info("run %s: stages %s", manifest.run_id, manifest.stages)

        try:
            self._run_stages(manifest, stages)
        except Exception as exc:
            manifest.status = RunStatus.FAILED
            manifest.error = f"{type(exc).__name__}: {exc}"
            raise
        else:
            manifest.status = RunStatus.SUCCEEDED
        finally:
            manifest.finished_at = self._clock()
            path = manifest.write(self._manifests_dir)
            logger.info("manifest written to %s", path)
        return manifest

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(UTC)

    def _run_stages(self, manifest: RunManifest, stages: Collection[PipelineStage]) -> None:
        if PipelineStage.TRANSFORM in stages and not self._can_reuse_parquet(manifest):
            clean = self._extract_and_transform(manifest)
        else:
            clean = self._store.read()
            manifest.artifacts.extend(self._store.describe(clean))

        if PipelineStage.LOAD not in stages:
            return
        if self._concurrent_loads and self._load_rounds == 1 and len(self._loaders) > 1:
            # Not a measurement: a rebuild between measurements, where only the end state counts.
            manifest.concurrent_loads = True
            with ThreadPoolExecutor(len(self._loaders)) as pool:
                for future in [
                    pool.submit(self._load, manifest, loader, clean, 0) for loader in self._loaders
                ]:
                    future.result()
            order = Target.all()
            manifest.loads.sort(key=lambda record: order.index(record.target))
            return
        for load_round in range(self._load_rounds):
            for loader in self._round_order(load_round):
                self._load(manifest, loader, clean, load_round)

    def _stamp(self, manifest: RunManifest) -> dict[str, object]:
        """What makes a Parquet set reproducible: the code, the seed, the level and the inputs."""
        return {
            "level": self._context.level.value,
            "seed": self._context.seed,
            "code_version": self._context.code_version,
            "inputs": {input_file.path: input_file.sha256 for input_file in manifest.inputs},
        }

    def _record_inputs(self, manifest: RunManifest) -> None:
        for extractor in self._extractors:
            manifest.inputs.extend(
                InputFileDto(extractor.source, str(path), FileHash.sha256(path))
                for path in extractor.inputs
            )

    def _can_reuse_parquet(self, manifest: RunManifest) -> bool:
        """The set on disk was produced by this code version, seed and level from these inputs.

        An unknown version never qualifies: the code that produced the set is not known.
        """
        if not self._reuse_parquet or self._context.code_version == AppSettings.UNKNOWN_VERSION:
            return False
        self._record_inputs(manifest)
        stamp = self._store.stamp()
        reusable = stamp is not None and stamp == self._stamp(manifest)
        if reusable:
            manifest.reused_parquet = True
            logger.info("reusing the Parquet set in %s", self._store.directory)
        else:
            manifest.inputs.clear()  # recorded again by the transform
        return reusable

    def _round_order(self, load_round: int) -> list[ILoader]:
        """Rotates the order in each round, so no target always loads first."""
        if not self._loaders:
            return []
        offset = load_round % len(self._loaders)
        return self._loaders[offset:] + self._loaders[:offset]

    def _extract_and_transform(self, manifest: RunManifest) -> TableSet:
        raw: dict[str, pd.DataFrame] = {}
        self._record_inputs(manifest)
        for extractor in self._extractors:
            tables = extractor.extract()
            clash = raw.keys() & tables.keys()
            if clash:
                msg = (
                    f"source '{extractor.source}' repeats tables already extracted: {sorted(clash)}"
                )
                raise PipelineError(msg)
            raw.update(tables)
            manifest.sources.append(extractor.source)
            logger.info("extract %s: %s", extractor.source, {n: len(t) for n, t in tables.items()})

        manifest.gates.append(self._raw_gate.enforce(raw))

        current: TableSet = raw
        for transformer in self._transformers:
            current = transformer.transform(current, self._context)
            manifest.transformers.append(transformer.name)
            logger.info("transform %s", transformer.name)

        manifest.gates.append(self._clean_gate.enforce(current))
        manifest.artifacts.extend(self._store.write(current, stamp=self._stamp(manifest)))
        # The loaders always read from the Parquet, even in this run: that way they get exactly the
        # same types as in a run with only the LOAD stage.
        return self._store.read()

    def _load(
        self, manifest: RunManifest, loader: ILoader, tables: TableSet, load_round: int
    ) -> None:
        loader.prepare(tables)
        with Stopwatch() as sw:
            written = loader.load()
        counts = dict(loader.count())
        expected = dict(loader.expected_counts(tables))
        logger.info("load %s: %.1f ms, %s", loader.target, sw.elapsed_ms, dict(written))
        manifest.loads.append(
            LoadRecordDto(loader.target, load_round, dict(written), counts, expected, sw.elapsed_ns)
        )
        if counts != expected:
            msg = f"wrong counts in '{loader.target}': {counts}, expected {expected}"
            raise PipelineError(msg)
