from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING, Any

from reldoc.benchmark.summary.MarkdownTable import MarkdownTable
from reldoc.benchmark.summary.ReportShelf import ReportShelf
from reldoc.benchmark.summary.ResultsSummary import ResultsSummary

if TYPE_CHECKING:
    from pathlib import Path


def save(directory: Path, name: str, body: dict[str, Any], age: int = 0) -> None:
    path = directory / name
    path.write_text(json.dumps(body), encoding="utf-8")
    os.utime(path, (1_000_000 + age, 1_000_000 + age))


def timing(improvements: dict[str, bool] | None, mysql: float, mongo: float) -> dict[str, Any]:
    return {
        "kind": "time",
        "status": "succeeded",
        "parameters": {"improvements": improvements},
        "summary": [
            {"operation": "R9", "target": "mysql", "p50_ms": mysql},
            {"operation": "R9", "target": "mongo", "p50_ms": mongo},
        ],
    }


def test_the_summary_puts_before_and_after_side_by_side(tmp_path: Path) -> None:
    save(tmp_path, "time-100k-a.json", timing(None, 100.0, 50.0), age=1)
    save(tmp_path, "time-100k-b.json", timing({"stored_average": True}, 10.0, 48.0), age=2)

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()

    [row] = [line for line in markdown.splitlines() if line.startswith("| R9")]
    assert "10.0x faster" in row
    assert "same" in row
    assert row.rstrip(" |").endswith("MySQL")


def test_the_loads_and_checks_come_from_the_etl_and_verify_reports(tmp_path: Path) -> None:
    etl = {
        "run_id": "r1",
        "level": "100k",
        "status": "succeeded",
        "loads": [{"target": "mysql", "elapsed_ns": 8e9}, {"target": "mongo", "elapsed_ns": 2e9}],
    }
    save(tmp_path, "20261104T120000Z-r1.json", etl)
    checks = [{"name": "counts", "passed": True, "detail": "equal"}]
    save(tmp_path, "verify-1.json", {"checks": checks, "passed": True})

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()

    assert "| MySQL    | 1     | 8.00" in markdown
    assert "1 of 1 checks passed." in markdown


def test_a_failed_report_is_never_summarised(tmp_path: Path) -> None:
    failed = {**timing(None, 1.0, 1.0), "status": "failed"}
    save(tmp_path, "time-100k-a.json", failed)

    assert "No reports yet" in ResultsSummary(ReportShelf(tmp_path)).markdown()


def test_a_change_under_ten_percent_reads_as_the_same() -> None:
    assert MarkdownTable.factor(10.0, 9.5) == "same"
    assert MarkdownTable.factor(10.0, 20.0) == "2.0x slower"
    assert MarkdownTable.factor(None, 1.0) == "-"


def test_a_result_watched_live_is_marked_as_not_official(tmp_path: Path) -> None:
    save(tmp_path, "time-100k-a.json", {**timing(None, 1.0, 1.0), "monitoring": True})

    assert "not an official result" in ResultsSummary(ReportShelf(tmp_path)).markdown()
