from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Self

from reldoc.benchmark.reporting.EngineStateReader import EngineStateReader
from reldoc.benchmark.reporting.EnvironmentSnapshot import EnvironmentSnapshot
from reldoc.benchmark.reporting.ManifestFile import ManifestFile

if TYPE_CHECKING:
    from pathlib import Path
    from types import TracebackType

    from reldoc.bootstrap.Workbench import Workbench

logger = logging.getLogger(__name__)


class MeasurementReport:
    def __init__(self, workbench: Workbench, kind: str, **parameters: Any) -> None:  # noqa: ANN401 - JSON
        app = workbench.settings.app
        self._workbench = workbench
        self._manifest = ManifestFile(app.manifests_dir, f"{kind}-{app.level}")
        self._header: dict[str, Any] = {
            "kind": kind,
            "level": app.level.value,
            "sample_seed": app.sample_seed,
            "workload_seed": app.workload_seed,
            "code_version": app.code_version,
            "monitoring": app.monitoring,
            "session": app.session,
            "parameters": parameters,
            "environment": EnvironmentSnapshot.take(),
            "engines_before": EngineStateReader.state(workbench),
        }
        self.body: dict[str, Any] = {}

    @property
    def path(self) -> Path:
        return self._manifest.path

    def save_progress(self) -> None:
        self._manifest.save({"status": "running", "error": None, **self._header, **self.body})

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._manifest.save(
            {
                "status": "succeeded" if exc is None else "failed",
                "error": None if exc is None else f"{type(exc).__name__}: {exc}",
                **self._header,
                "engines_after": self._engines_after(),
                **self.body,
            }
        )

    def _engines_after(self) -> dict[str, Any] | None:
        try:
            return {str(k): v for k, v in EngineStateReader.state(self._workbench).items()}
        except Exception:  # The report must be saved even if a database is down.
            logger.exception("could not read the databases' state at the end")
            return None
