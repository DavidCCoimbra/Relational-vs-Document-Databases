"""ETL pipeline orchestration.

    extract (per source) -> raw gate -> transform (in chain) -> clean gate -> Parquet
                                                                                |
                                       fan-out load: MySQL, MongoDB  <----------+

The stages can run in isolation: `TRANSFORM` produces the Parquet; `LOAD` reads the existing one.
"""

from __future__ import annotations

import gc
import logging
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, ClassVar

from reldoc.framework.core.bench.Stopwatch import Stopwatch
from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.core.files.JsonFile import JsonFile
from reldoc.framework.core.files.RecordName import RecordName
from reldoc.framework.etl.manifest.dtos.InputFileDto import InputFileDto
from reldoc.framework.etl.manifest.dtos.LoadRecordDto import LoadRecordDto
from reldoc.framework.etl.manifest.dtos.RunManifestDto import RunManifestDto
from reldoc.framework.etl.manifest.enums.RunStatus import RunStatus
from reldoc.framework.etl.parquet.FileHash import FileHash
from reldoc.framework.etl.pipeline.enums.PipelineStage import PipelineStage

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Sequence
    from pathlib import Path

    import pandas as pd

    from reldoc.framework.etl.contracts.IExtractor import IExtractor
    from reldoc.framework.etl.contracts.ILoader import ILoader
    from reldoc.framework.etl.contracts.ITransformer import ITransformer
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.dtos.RunContextDto import RunContextDto
    from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
    from reldoc.framework.etl.quality.QualityGate import QualityGate

logger = logging.getLogger(__name__)


class Pipeline:
    RUN_ID_FORMAT: ClassVar[str] = "%Y%m%dT%H%M%SZ"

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
        context: RunContextDto,
        load_rounds: int = 1,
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
        self._clock = clock or self._utc_now

    def run(self, stages: Collection[PipelineStage] = PipelineStage.all()) -> RunManifestDto:
        """Runs the stages. The manifest is always written, also when the run fails."""
        started = self._clock()
        short_id = uuid.uuid4().hex[:8]
        manifest = RunManifestDto(
            run_id=f"{started:{self.RUN_ID_FORMAT}}-{short_id}",
            started_at=started,
            seed=self._context.seed,
            level=self._context.level,
            code_version=self._context.code_version,
            workers=self._context.workers,
            session=self._context.session,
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
            path = JsonFile.save(
                self._manifests_dir / f"{self._file_name(short_id, started)}.json",
                manifest.to_dict(),
            )
            logger.info("manifest written to %s", path)
        return manifest

    @staticmethod
    def _file_name(short_id: str, started: datetime) -> str:
        return RecordName.of(f"etl_{short_id}", started)

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(UTC)

    def _run_stages(self, manifest: RunManifestDto, stages: Collection[PipelineStage]) -> None:
        if PipelineStage.TRANSFORM in stages:
            clean = self._extract_and_transform(manifest)
        else:
            clean = self._store.read()
            manifest.artifacts.extend(self._store.describe(clean))

        if PipelineStage.LOAD not in stages:
            return
        for load_round in range(self._load_rounds):
            for loader in self._round_order(load_round):
                self._load(manifest, loader, clean, load_round)

    def _record_inputs(self, manifest: RunManifestDto) -> None:
        for extractor in self._extractors:
            manifest.inputs.extend(
                InputFileDto(extractor.source, str(path), FileHash.sha256(path))
                for path in extractor.inputs
            )

    def _round_order(self, load_round: int) -> list[ILoader]:
        """Rotates the order in each round, so no target always loads first."""
        if not self._loaders:
            return []
        offset = load_round % len(self._loaders)
        return self._loaders[offset:] + self._loaders[:offset]

    def _extract_and_transform(self, manifest: RunManifestDto) -> TableSet:
        raw = self._extract(manifest)
        manifest.gates.append(self._raw_gate.enforce(raw))
        clean = self._transform(manifest, raw)
        manifest.gates.append(self._clean_gate.enforce(clean))
        manifest.artifacts.extend(self._store.write(clean))
        # The loaders always read from the Parquet, even in this run: that way they get exactly the
        # same types as in a run with only the LOAD stage.
        return self._store.read()

    def _extract(self, manifest: RunManifestDto) -> TableSet:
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
        return raw

    def _transform(self, manifest: RunManifestDto, raw: TableSet) -> TableSet:
        current = raw
        for transformer in self._transformers:
            current = transformer.transform(current, self._context)
            manifest.transformers.append(transformer.name)
            logger.info("transform %s", transformer.name)
        return current

    def _load(
        self, manifest: RunManifestDto, loader: ILoader, tables: TableSet, load_round: int
    ) -> None:
        loader.prepare(tables)
        gc.collect()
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
        loader.finish()
