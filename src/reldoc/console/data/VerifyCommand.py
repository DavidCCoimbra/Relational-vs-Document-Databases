from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.metrics.PrometheusSnapshot import PrometheusSnapshot
from reldoc.framework.core.files.JsonFile import JsonFile
from reldoc.framework.core.files.RecordName import RecordName
from reldoc.ingestion.verify.DatabaseVerifier import DatabaseVerifier

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class VerifyCommand(CommandBase):
    name = "verify"
    help = "compares the contents of the two DBs"

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            verifier = DatabaseVerifier(workbench.mysql.engine, workbench.mongo.database)
            report = verifier.verify(seed=settings.app.workload_seed)
        if settings.app.monitoring:
            PrometheusSnapshot.verify(settings.app.pushgateway, report.checks)
        name = f"{RecordName.of('verify', report.checked_at)}.json"
        record = {**report.record(), "session": settings.app.session}
        path = JsonFile.save(settings.app.manifests_dir / name, record)
        for check in report.checks:
            mark = "OK" if check.passed else "FAIL"
            sys.stdout.write(f"{mark:<5}{check.name}: {check.detail}\n")
        sys.stdout.write(f"report at {path}\n")
        return 0 if report.passed else 1
