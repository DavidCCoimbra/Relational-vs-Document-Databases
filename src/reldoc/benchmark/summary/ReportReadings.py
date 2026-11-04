from __future__ import annotations

import statistics
from typing import TYPE_CHECKING

from reldoc.framework.core.config.enums.Target import Target

if TYPE_CHECKING:
    from reldoc.benchmark.summary.ReportShelf import Report


class ReportReadings:
    @staticmethod
    def time_medians(report: Report | None) -> dict[tuple[str, Target], float]:
        if report is None:
            return {}
        return {
            (row["operation"], Target(row["target"])): row["p50_ms"] for row in report["summary"]
        }

    @staticmethod
    def throughput(report: Report | None) -> dict[tuple[int, str, Target], float]:
        if report is None:
            return {}
        groups: dict[tuple[int, str, Target], list[float]] = {}
        for result in report.get("results", []):
            if result["measured"]:
                key = (result["clients"], result["choice"], Target(result["target"]))
                groups.setdefault(key, []).append(result["operations_per_s"])
        return {key: statistics.median(values) for key, values in groups.items()}

    @staticmethod
    def load_seconds(etl: Report | None) -> dict[Target, list[float]]:
        if etl is None:
            return {}
        seconds: dict[Target, list[float]] = {}
        for load in etl["loads"]:
            seconds.setdefault(Target(load["target"]), []).append(load["elapsed_ns"] / 1e9)
        return seconds

    @staticmethod
    def storage_mb(report: Report | None) -> dict[Target, tuple[float, float]]:
        if report is None:
            return {}
        return {
            Target(target): (sizes["data_bytes"] / 1e6, sizes["index_bytes"] / 1e6)
            for target, sizes in report["sizes"].items()
        }
