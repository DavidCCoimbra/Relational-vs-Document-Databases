from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from reldoc.benchmark.summary.MarkdownTable import MarkdownTable
from reldoc.benchmark.summary.ReportShelf import ReportShelf
from reldoc.benchmark.summary.ResultsSummary import ResultsSummary
from reldoc.benchmark.summary.SessionTimes import SessionTimes

if TYPE_CHECKING:
    from pathlib import Path


def save(directory: Path, name: str, body: dict[str, Any]) -> None:
    (directory / name).write_text(json.dumps(body), encoding="utf-8")


def timing(
    improvements: dict[str, bool] | None, mysql: float, mongo: float, *, label: str = ""
) -> dict[str, Any]:
    return {
        "kind": "time",
        "status": "succeeded",
        "parameters": {"improvements": improvements, "label": label},
        "summary": [
            {"operation": "R9", "target": "mysql", "p50_ms": mysql},
            {"operation": "R9", "target": "mongo", "p50_ms": mongo},
        ],
    }


def test_the_summary_puts_before_and_after_side_by_side(tmp_path: Path) -> None:
    save(tmp_path, "2026_11_04_100000_time-100k.json", timing(None, 100.0, 50.0))
    save(tmp_path, "2026_11_04_100100_time-100k.json", timing({"stored_average": True}, 10.0, 48.0))

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()

    [row] = [line for line in markdown.splitlines() if line.startswith("| R9")]
    assert "10.0x faster" in row
    assert "same" in row
    assert row.rstrip(" |").endswith("MySQL")


def test_a_labeled_timing_is_kept_out_of_before_and_after(tmp_path: Path) -> None:
    improved = {"stored_average": True}
    save(tmp_path, "2026_11_04_100000_time-100k.json", timing(None, 100.0, 50.0))
    save(tmp_path, "2026_11_04_100100_time-100k.json", timing(improved, 10.0, 48.0))
    save(
        tmp_path,
        "2026_11_04_100200_time-100k.json",
        timing(improved, 5.0, 24.0, label="every-group"),
    )

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()
    before_and_after, every_group = markdown.split("## Every index group")

    [row] = [line for line in before_and_after.splitlines() if line.startswith("| R9")]
    assert "10.0x faster" in row
    [row] = [line for line in every_group.splitlines() if line.startswith("| R9")]
    assert "2.0x faster" in row


def test_the_loads_and_checks_come_from_the_etl_and_verify_reports(tmp_path: Path) -> None:
    etl = {
        "run_id": "r1",
        "level": "100k",
        "status": "succeeded",
        "loads": [{"target": "mysql", "elapsed_ns": 8e9}, {"target": "mongo", "elapsed_ns": 2e9}],
    }
    save(tmp_path, "2026_11_04_120000_etl_r1.json", etl)
    checks = [{"name": "counts", "passed": True, "detail": "equal"}]
    save(tmp_path, "2026_11_04_120100_verify.json", {"checks": checks, "passed": True})

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()

    assert "| MySQL    | 1     | 8.00" in markdown
    assert "1 of 1 checks passed." in markdown


def test_a_failed_report_is_never_summarised(tmp_path: Path) -> None:
    failed = {**timing(None, 1.0, 1.0), "status": "failed"}
    save(tmp_path, "2026_11_04_100000_time-100k.json", failed)

    assert "No reports yet" in ResultsSummary(ReportShelf(tmp_path)).markdown()


def test_a_change_under_ten_percent_reads_as_the_same() -> None:
    assert MarkdownTable.factor(10.0, 9.5) == "same"
    assert MarkdownTable.factor(10.0, 20.0) == "2.0x slower"
    assert MarkdownTable.factor(None, 1.0) == "-"


def test_the_latest_report_is_the_one_whose_name_comes_last(tmp_path: Path) -> None:
    save(tmp_path, "2026_11_04_100000_time-100k.json", timing(None, 1.0, 1.0))
    save(tmp_path, "2026_11_05_090000_time-100k.json", timing(None, 7.0, 7.0))

    report = ReportShelf(tmp_path).latest("*_time-*.json")

    assert report is not None
    assert report["summary"][0]["p50_ms"] == 7.0


def test_only_the_reports_of_one_session_are_paired(tmp_path: Path) -> None:
    old = {**timing({"stored_average": True}, 1.0, 1.0), "session": "old"}
    new = {**timing(None, 100.0, 50.0), "session": "new"}
    save(tmp_path, "2026_11_04_100000_time-100k.json", old)
    save(tmp_path, "2026_11_04_110000_time-100k.json", new)

    shelf = ReportShelf(tmp_path)
    markdown = ResultsSummary(shelf).markdown()

    assert shelf.session == "new"
    [row] = [line for line in markdown.splitlines() if line.startswith("| R9")]
    assert row.count("| -") >= 2, "the optimized report of another session is never used"


def test_the_reports_inside_a_session_folder_are_found(tmp_path: Path) -> None:
    folder = tmp_path / "2026_11_04_095900_level-0_abc"
    folder.mkdir()
    save(tmp_path, "2026_11_04_090000_time-100k.json", {**timing(None, 1.0, 1.0), "session": "old"})
    save(
        folder,
        "2026_11_04_100000_time-100k.json",
        {**timing(None, 7.0, 7.0), "session": folder.name},
    )

    shelf = ReportShelf(tmp_path)
    report = shelf.latest("*_time-*.json")

    assert shelf.session == folder.name
    assert report is not None
    assert report["summary"][0]["p50_ms"] == 7.0


def test_both_mixes_of_a_state_benchmark_are_shown(tmp_path: Path) -> None:
    rows = [{"state": [], "target": "mysql", "clients": 1, "operations_per_s": 10.0}]
    for share, name in ((0.8, "2026_11_04_100000"), (0, "2026_11_04_110000")):
        report = {"parameters": {"read_share": share}, "summary": rows}
        save(tmp_path, f"{name}_indexes-100k.json", report)

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()

    assert "Reads and writes." in markdown
    assert "Writes only." in markdown


def test_a_winner_within_ten_percent_is_about_the_same(tmp_path: Path) -> None:
    save(tmp_path, "2026_11_04_100000_time-100k.json", timing(None, 10.0, 10.5))

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()

    [row] = [line for line in markdown.splitlines() if line.startswith("| R9")]
    assert row.rstrip(" |").endswith("about the same")


def test_the_answers_before_and_after_are_listed(tmp_path: Path) -> None:
    before = {"answers": [{"operation": "R1", "same": True}], "all_same": True}
    after = {
        "parameters": {"improvements": {"stored_average": True}},
        "answers": [{"operation": "R1", "same": False}],
        "all_same": False,
    }
    save(tmp_path, "2026_11_04_100000_answers-100k.json", before)
    save(tmp_path, "2026_11_04_110000_answers-100k.json", after)

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()

    assert "Some answers DIFFER." in markdown
    assert "| R1    | same            | DIFFERENT      |" in markdown


def test_r10_comes_after_r9_in_the_table(tmp_path: Path) -> None:
    rows = [
        {"operation": op, "target": t, "p50_ms": 1.0, "p95_ms": 1.0, "runs": 2}
        for op in ("R1", "R10", "R2", "R9")
        for t in ("mysql", "mongo")
    ]
    save(tmp_path, "2026_11_04_100000_time-100k.json", {"parameters": {}, "summary": rows})

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()

    order = [line.split("|")[1].strip() for line in markdown.splitlines() if line.startswith("| R")]
    assert order == ["R1", "R2", "R9", "R10"]


def test_a_timing_measured_twice_says_whether_it_repeated(tmp_path: Path) -> None:
    def report(r9: float) -> dict[str, object]:
        rows = [
            {"operation": "R9", "target": t, "p50_ms": ms, "p95_ms": ms, "runs": 2}
            for t, ms in (("mysql", r9), ("mongo", 100.0))
        ]
        return {"level": "100k", "parameters": {}, "summary": rows}

    save(tmp_path, "2026_11_04_100000_time-100k.json", report(20.0))
    save(tmp_path, "2026_11_04_110000_time-100k.json", report(30.0))

    markdown = ResultsSummary(ReportShelf(tmp_path)).markdown()

    assert "## Repeated timings" in markdown
    assert "1 of 2 medians moved more than 10%" in markdown
    assert "+50.0%" in markdown


# --- SessionTimes -----------------------------------------------------------


def level_folder(directory: Path, name: str, lines: list[str]) -> Path:
    folder = directory / name
    folder.mkdir()
    (folder / "progress.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def test_each_step_and_the_whole_run_are_timed_across_midnight(tmp_path: Path) -> None:
    folder = level_folder(
        tmp_path,
        "2026_11_10_235800_level-1_abc",
        [
            "23:58:00  start  01-rebuild  [1/3] 0%",
            "00:01:00  done   01-rebuild",
            "00:01:00  start  02-time",
            "00:05:30  done   02-time",
            "00:05:30  start  98-summary",
        ],
    )

    times = SessionTimes.read(folder)

    assert times is not None
    assert times.steps() == [("01-rebuild", 180.0), ("02-time", 270.0)]
    assert times.total_seconds() == 450.0
    assert SessionTimes.duration(times.total_seconds()) == "7m 30s"


def test_a_dated_log_keeps_its_days_even_when_resumed_days_later(tmp_path: Path) -> None:
    folder = level_folder(
        tmp_path,
        "2026_11_10_100000_level-1_abc",
        [
            "2026-11-10 10:00:00  start  01-rebuild",
            "2026-11-10 10:02:00  done   01-rebuild",
            "2026-11-13 09:00:00  start  02-time",
            "2026-11-13 09:05:00  done   02-time",
        ],
    )

    times = SessionTimes.read(folder)

    assert times is not None
    assert times.steps() == [("01-rebuild", 120.0), ("02-time", 300.0)]
    assert times.total_seconds() == 3 * 86400 - 3600 + 300


def test_the_summary_opens_with_the_time_of_the_run(tmp_path: Path) -> None:
    session = "2026_11_10_100000_level-1_abc"
    level_folder(tmp_path, session, ["10:00:00  start  01-rebuild", "11:02:00  done   01-rebuild"])

    markdown = ResultsSummary(ReportShelf(tmp_path, session)).markdown()

    assert "## Time of the run" in markdown
    assert "Total: **1h 02m**" in markdown


def test_a_folder_without_a_log_has_no_times(tmp_path: Path) -> None:
    assert SessionTimes.read(tmp_path / "2026_11_10_100000_level-1_abc") is None
