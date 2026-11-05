from __future__ import annotations

import io
import json
import zipfile
from typing import TYPE_CHECKING, Any

import pandas as pd

from reldoc.benchmark.summary.ReportReadings import ReportReadings
from reldoc.benchmark.summary.ReportShelf import ReportShelf

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.benchmark.summary.ReportShelf import Report


class SessionReports:
    STATES: tuple[str, str] = ("before", "after")

    def __init__(self, manifests_dir: Path, session: str) -> None:
        self._dir = manifests_dir
        self._session = session
        self._shelf = ReportShelf(manifests_dir, session)

    def times(self) -> pd.DataFrame:
        rows = [
            {
                "operation": row["operation"],
                "target": row["target"],
                "state": state,
                "p50_ms": row["p50_ms"],
                "p95_ms": row["p95_ms"],
                "runs": row["runs"],
            }
            for state, report in self._by_state("*_time-*.json").items()
            for row in report.get("summary", [])
        ]
        return pd.DataFrame(
            rows, columns=["operation", "target", "state", "p50_ms", "p95_ms", "runs"]
        )

    def work(self) -> pd.DataFrame:
        """Rows read and returned per call, when the timing ran with --detailed."""
        rows = [
            {
                "operation": call["operation"],
                "target": call["target"],
                "state": state,
                "rows_read": call.get("rows_read"),
                "rows_returned": call.get("rows"),
            }
            for state, report in self._by_state("*_time-*.json").items()
            for call in report.get("calls", [])
            if call.get("measured") and call.get("rows_read") is not None
        ]
        frame = pd.DataFrame(
            rows, columns=["operation", "target", "state", "rows_read", "rows_returned"]
        )
        if frame.empty:
            return frame
        return frame.groupby(["operation", "target", "state"], as_index=False).median()

    def answers(self) -> dict[str, list[dict[str, Any]]]:
        return {
            state: report.get("answers", [])
            for state, report in self._by_state("*_answers-*.json").items()
        }

    def inputs(self) -> dict[str, Any]:
        for report in self._by_state("*_answers-*.json").values():
            return dict(report.get("parameters", {}).get("inputs", {}))
        return {}

    def verify(self) -> pd.DataFrame:
        report = self._shelf.latest("*_verify.json")
        checks = report.get("checks", []) if report else []
        return pd.DataFrame(checks, columns=["name", "passed", "detail"])

    def loads(self) -> pd.DataFrame:
        etl = self._shelf.latest_etl()
        rows = [
            {"target": target.value, "round": i, "seconds": seconds}
            for target, times in ReportReadings.load_seconds(etl).items()
            for i, seconds in enumerate(times)
        ]
        return pd.DataFrame(rows, columns=["target", "round", "seconds"])

    def counts(self) -> pd.DataFrame:
        etl = self._shelf.latest_etl()
        rows = [
            {"target": load["target"], "table": table, "rows": rows}
            for load in (etl or {}).get("loads", [])
            if load.get("load_round", 0) == 0
            for table, rows in load.get("counts_after", {}).items()
        ]
        return pd.DataFrame(rows, columns=["target", "table", "rows"])

    def storage(self) -> pd.DataFrame:
        rows = []
        for state, label in zip(self.STATES, ("baseline", "optimized"), strict=True):
            report = self._shelf.latest(f"*_storage-{label}-*.json")
            for target, (data, indexes) in ReportReadings.storage_mb(report).items():
                rows.append(
                    {"target": target.value, "state": state, "data_mb": data, "indexes_mb": indexes}
                )
        return pd.DataFrame(rows, columns=["target", "state", "data_mb", "indexes_mb"])

    def concurrency(self) -> pd.DataFrame:
        rows = [
            {
                "clients": clients,
                "movies": choice,
                "target": target.value,
                "state": state,
                "ops_per_s": ops,
            }
            for state, report in self._by_state("*_concurrency-*.json").items()
            for (clients, choice, target), ops in ReportReadings.throughput(report).items()
        ]
        return pd.DataFrame(rows, columns=["clients", "movies", "target", "state", "ops_per_s"])

    def plans(self) -> dict[str, Report]:
        return {
            state: report
            for state, label in zip(self.STATES, ("baseline", "optimized"), strict=True)
            if (report := self._shelf.latest(f"*_plans-{label}-*.json")) is not None
        }

    def machine(self) -> dict[str, Any]:
        """Where the timing ran: the machine, the CPUs, and each engine's durability and cache."""
        report = next(iter(self._by_state("*_time-*.json").values()), None)
        if report is None:
            return {}
        engines = report.get("engines_before", {})
        return {
            **{f"machine · {k}": v for k, v in report.get("environment", {}).items()},
            **{
                f"{target} · {k}": v
                for target, state in engines.items()
                for k, v in state.items()
                if k not in {"status", "cpu_usec"}
            },
        }

    def archive(self) -> bytes:
        """Every report of the session and its folder (steps, logs), as one ZIP."""
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(self._dir.glob("*.json")):
                if json.loads(path.read_text(encoding="utf-8")).get("session") == self._session:
                    archive.write(path, f"reports/{path.name}")
            folder = self._dir / self._session
            for path in sorted(folder.iterdir()) if folder.is_dir() else []:
                archive.write(path, f"session/{path.name}")
        return buffer.getvalue()

    def monitored(self) -> bool:
        return any(report.get("monitoring") for report in self._by_state("*_time-*.json").values())

    def _by_state(self, pattern: str) -> dict[str, Report]:
        found = {
            "before": self._shelf.latest(pattern, lambda r: not ReportShelf.optimized(r)),
            "after": self._shelf.latest(pattern, ReportShelf.optimized),
        }
        return {state: report for state, report in found.items() if report is not None}
