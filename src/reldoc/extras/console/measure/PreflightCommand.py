from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.benchmark.reporting.EnvironmentSnapshot import EnvironmentSnapshot
from reldoc.benchmark.reporting.ManifestFile import ManifestFile
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.preflight.PreflightChecker import PreflightChecker

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class PreflightCommand(CommandBase):
    name = "preflight"
    help = "checks everything that would spoil an official measurement, and saves the environment"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--optimized", action="store_true", help="expect the final design")

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            checks = PreflightChecker(workbench).check(optimized=args.optimized)
        manifest = ManifestFile(settings.app.manifests_dir, "preflight")
        manifest.save(
            {
                "code_version": settings.app.code_version,
                "environment": EnvironmentSnapshot.take(),
                "checks": [(check.name, check.passed, check.detail) for check in checks],
            }
        )
        for check in checks:
            mark = "OK" if check.passed else "FAIL"
            sys.stdout.write(f"{mark:<5}{check.name}: {check.detail}\n")
        return 0 if all(check.passed for check in checks) else 1
