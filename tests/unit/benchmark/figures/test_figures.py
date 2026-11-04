from __future__ import annotations

import json
from typing import TYPE_CHECKING

from reldoc.benchmark.figures.ResultsFigures import ResultsFigures
from reldoc.benchmark.summary.ReportShelf import ReportShelf

if TYPE_CHECKING:
    from pathlib import Path


def test_each_figure_is_saved_as_pdf_and_png(tmp_path: Path) -> None:
    reports = tmp_path / "manifests"
    reports.mkdir()
    timing = {
        "status": "succeeded",
        "parameters": {"improvements": None},
        "summary": [
            {"operation": "R1", "target": "mysql", "p50_ms": 3.0},
            {"operation": "R1", "target": "mongo", "p50_ms": 5.0},
        ],
    }
    (reports / "2026_11_04_100000_time-100k.json").write_text(json.dumps(timing), encoding="utf-8")

    saved = ResultsFigures(ReportShelf(reports), tmp_path / "figures").draw()

    assert sorted(path.name for path in saved) == ["query-times.pdf", "query-times.png"]
    assert all(path.stat().st_size > 0 for path in saved)


def test_without_reports_nothing_is_drawn(tmp_path: Path) -> None:
    assert ResultsFigures(ReportShelf(tmp_path), tmp_path / "figures").draw() == []
