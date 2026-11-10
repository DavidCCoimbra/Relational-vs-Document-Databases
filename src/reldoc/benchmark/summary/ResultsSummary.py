from __future__ import annotations

import statistics
from datetime import UTC, datetime
from typing import TYPE_CHECKING, ClassVar

from reldoc.benchmark.summary.MarkdownTable import MarkdownTable
from reldoc.benchmark.summary.ReportReadings import ReportReadings
from reldoc.benchmark.summary.ReportShelf import ReportShelf
from reldoc.benchmark.summary.SessionTimes import SessionTimes
from reldoc.benchmark.timing.OperationOrder import OperationOrder
from reldoc.framework.core.config.enums.Target import Target

if TYPE_CHECKING:
    from reldoc.benchmark.summary.ReportShelf import Report

type Cells = list[str]


class ResultsSummary:
    REPEATS: ClassVar[int] = 2
    REPEAT_TOLERANCE_PCT: ClassVar[int] = 10
    TIME_REPORTS: ClassVar[str] = "*_time-*.json"
    EVERY_GROUP: ClassVar[str] = "every-group"
    ANSWER_REPORTS: ClassVar[str] = "*_answers-*.json"
    CONCURRENCY_REPORTS: ClassVar[str] = "*_concurrency-*.json"

    def __init__(self, shelf: ReportShelf) -> None:
        self._shelf = shelf

    def markdown(self) -> str:
        sections = [
            self._run_time(),
            self._loads(),
            self._verification(),
            self._answers(),
            self._times(),
            self._every_group(),
            self._repeats(),
            self._storage(),
            self._concurrency(),
            self._states("indexes", "Index groups, one at a time"),
            self._states("improvements", "Query and schema improvements"),
        ]
        found = [section for section in sections if section]
        body = (
            "\n\n".join(found) if found else "No reports yet: run a level first (`make level-1`)."
        )
        session = f" Session {self._shelf.session}." if self._shelf.session else ""
        stamp = f"Summarised at {datetime.now(UTC):%Y-%m-%d %H:%M} UTC.{session}"
        return f"# Results\n\n{stamp}\n\n{body}\n"

    def _run_time(self) -> str | None:
        folder = self._shelf.session_folder
        times = SessionTimes.read(folder) if folder else None
        if times is None or not times.steps():
            return None
        rows = [[step, SessionTimes.duration(seconds)] for step, seconds in times.steps()]
        table = MarkdownTable.of(["Step", "Time"], rows)
        total = SessionTimes.duration(times.total_seconds())
        return (
            f"## Time of the run\n\nTotal: **{total}**, from the first step to the summary.\n\n"
            f"{table}"
        )

    def _loads(self) -> str | None:
        etl = self._shelf.latest_etl()
        if etl is None:
            return None
        rows = [
            [target.label, str(len(times)), MarkdownTable.number(statistics.median(times))]
            for target, times in ReportReadings.load_seconds(etl).items()
        ]
        table = MarkdownTable.of(["Database", "Loads", "Median (s)"], rows)
        return f"## Ingestion\n\nLevel {etl['level']}, run {etl['run_id']}.\n\n{table}"

    def _verification(self) -> str | None:
        report = self._shelf.latest("*_verify.json")
        if report is None:
            return None
        checks = report["checks"]
        rows = [[c["name"], "OK" if c["passed"] else "FAILED", c["detail"]] for c in checks]
        passed = sum(check["passed"] for check in checks)
        table = MarkdownTable.of(["Check", "Result", "Detail"], rows)
        return f"## Equivalence\n\n{passed} of {len(checks)} checks passed.\n\n{table}"

    def _answers(self) -> str | None:
        states = {
            "before": self._shelf.latest(self.ANSWER_REPORTS, ReportShelf.baseline),
            "after": self._shelf.latest(self.ANSWER_REPORTS, ReportShelf.optimized),
        }
        found = {state: report for state, report in states.items() if report}
        if not found:
            return None
        verdicts: dict[str, dict[str, str]] = {}
        for state, report in found.items():
            for answer in report["answers"]:
                verdicts.setdefault(answer["operation"], {})[state] = (
                    "same" if answer["same"] else "DIFFERENT"
                )
        rows = [
            [operation, *(by_state.get(state, "-") for state in found)]
            for operation, by_state in verdicts.items()
        ]
        table = MarkdownTable.of(["Query", *(f"Answers, {state}" for state in found)], rows)
        same = all(report["all_same"] for report in found.values())
        verdict = "Both databases give the same answers." if same else "Some answers DIFFER."
        return f"## Same answers\n\n{verdict}\n\n{table}"

    def _times(self) -> str | None:
        before = self._shelf.latest(self.TIME_REPORTS, ReportShelf.baseline)
        after = self._shelf.latest(self.TIME_REPORTS, ReportShelf.optimized)
        if before is None and after is None:
            return None
        medians = {
            "before": ReportReadings.time_medians(before),
            "after": ReportReadings.time_medians(after),
        }
        operations = OperationOrder.sort([op for state in medians.values() for op, _ in state])
        rows: list[Cells] = []
        for operation in operations:
            row = [operation]
            for target in Target.all():
                old = medians["before"].get((operation, target))
                new = medians["after"].get((operation, target))
                row += [
                    MarkdownTable.number(old),
                    MarkdownTable.number(new),
                    MarkdownTable.factor(old, new),
                ]
            row.append(self._faster(medians["after"] or medians["before"], operation))
            rows.append(row)
        header = ["Operation"]
        for target in Target.all():
            header += [f"{target.label} before", f"{target.label} after", f"{target.label} change"]
        header.append("Faster, after" if medians["after"] else "Faster")
        table = MarkdownTable.of(header, rows)
        return f"## Time of each query and write\n\nMedian in ms, one call at a time.\n\n{table}"

    def _every_group(self) -> str | None:
        """The final design against every index group at once, to see what the others would add."""
        kept = self._shelf.latest(self.TIME_REPORTS, ReportShelf.optimized)
        every = self._shelf.latest(
            self.TIME_REPORTS,
            lambda report: report.get("parameters", {}).get("label") == self.EVERY_GROUP,
        )
        if kept is None or every is None:
            return None
        medians = {
            "kept": ReportReadings.time_medians(kept),
            "every": ReportReadings.time_medians(every),
        }
        rows: list[Cells] = []
        for operation in OperationOrder.sort([op for op, _ in medians["kept"]]):
            row = [operation]
            for target in Target.all():
                old = medians["kept"].get((operation, target))
                new = medians["every"].get((operation, target))
                row += [MarkdownTable.number(old), MarkdownTable.number(new)]
                row.append(MarkdownTable.factor(old, new))
            rows.append(row)
        header = ["Operation"]
        for target in Target.all():
            header += [
                f"{target.label} kept",
                f"{target.label} every group",
                f"{target.label} change",
            ]
        return (
            "## Every index group\n\n"
            "Median in ms with the kept groups, and with all six at once.\n\n"
            f"{MarkdownTable.of(header, rows)}"
        )

    def _repeats(self) -> str | None:
        """Each time measured more than once in the session, first against last."""
        rows: list[Cells] = []
        for (level, state), reports in self._repeat_groups().items():
            if len(reports) >= self.REPEATS:
                rows += self._repeat_rows(level, state, reports[0], reports[-1])
        if not rows:
            return None
        header = ["Data", "State", "Operation", "Database", "First", "Again", "Change", "Result"]
        moved = sum(row[-1] == "MOVED" for row in rows)
        return (
            "## Repeated timings\n\nThe same timing, measured again later in the session"
            f" (median, ms). {self._repeat_verdict(moved, len(rows))}\n\n"
            f"{MarkdownTable.of(header, rows)}"
        )

    def _repeat_groups(self) -> dict[tuple[str, str], list[Report]]:
        groups: dict[tuple[str, str], list[Report]] = {}
        for report in self._shelf.all(self.TIME_REPORTS):
            if ReportShelf.labeled(report):
                continue
            state = "after" if ReportShelf.optimized(report) else "before"
            groups.setdefault((str(report.get("level", "")), state), []).append(report)
        return groups

    def _repeat_rows(self, level: str, state: str, first: Report, last: Report) -> list[Cells]:
        first_medians = ReportReadings.time_medians(first)
        last_medians = ReportReadings.time_medians(last)
        rows: list[Cells] = []
        for operation in OperationOrder.sort([op for op, _ in first_medians]):
            for target in Target.all():
                old = first_medians.get((operation, target))
                new = last_medians.get((operation, target))
                if old is None or new is None or old <= 0:
                    continue
                change = 100 * (new - old) / old
                flag = "MOVED" if abs(change) > self.REPEAT_TOLERANCE_PCT else "steady"
                rows.append(
                    [
                        level,
                        state,
                        operation,
                        target.label,
                        MarkdownTable.number(old),
                        MarkdownTable.number(new),
                        f"{change:+.1f}%",
                        flag,
                    ]
                )
        return rows

    def _repeat_verdict(self, moved: int, total: int) -> str:
        if moved:
            return (
                f"{moved} of {total} medians moved more than {self.REPEAT_TOLERANCE_PCT}%:"
                " read those numbers with care."
            )
        return f"Every median repeated within {self.REPEAT_TOLERANCE_PCT}%."

    def _storage(self) -> str | None:
        reports = {
            label: self._shelf.latest(f"*_storage-{label}-*.json")
            for label in ("baseline", "optimized")
        }
        if not any(reports.values()):
            return None
        sizes = {label: ReportReadings.storage_mb(report) for label, report in reports.items()}
        rows: list[Cells] = []
        for target in Target.all():
            row = [target.label]
            for by_target in sizes.values():
                data, indexes = by_target.get(target, (None, None))
                row += [MarkdownTable.number(data, 1), MarkdownTable.number(indexes, 1)]
            rows.append(row)
        header = ["Database", "Data before", "Indexes before", "Data after", "Indexes after"]
        return f"## Storage\n\nIn MB.\n\n{MarkdownTable.of(header, rows)}"

    def _concurrency(self) -> str | None:
        before = self._shelf.latest(self.CONCURRENCY_REPORTS, ReportShelf.baseline)
        after = self._shelf.latest(self.CONCURRENCY_REPORTS, ReportShelf.optimized)
        if before is None and after is None:
            return None
        throughput = {
            "before": ReportReadings.throughput(before),
            "after": ReportReadings.throughput(after),
        }
        cells = sorted(
            {(clients, choice) for state in throughput.values() for clients, choice, _ in state}
        )
        rows = [
            [
                str(clients),
                choice,
                *(
                    MarkdownTable.number(throughput[state].get((clients, choice, target)), 1)
                    for target in Target.all()
                    for state in ("before", "after")
                ),
            ]
            for clients, choice in cells
        ]
        header = ["Clients", "Movies"]
        for target in Target.all():
            header += [f"{target.label} before", f"{target.label} after"]
        table = MarkdownTable.of(header, rows)
        intro = "Operations per second, median of the measured runs."
        return f"## Concurrent clients\n\n{intro}\n\n{table}"

    def _states(self, kind: str, title: str) -> str | None:
        mixes = {
            "Reads and writes": lambda r: r.get("parameters", {}).get("read_share") != 0,
            "Writes only": lambda r: r.get("parameters", {}).get("read_share") == 0,
        }
        tables = []
        for mix, accept in mixes.items():
            report = self._shelf.latest(f"*_{kind}-*.json", accept)
            if report and report.get("summary"):
                tables.append(f"{mix}.\n\n{self._state_table(report)}")
        return f"## {title}\n\n" + "\n\n".join(tables) if tables else None

    @staticmethod
    def _state_table(report: Report) -> str:
        ops: dict[tuple[str, int], dict[str, float]] = {}
        for row in report["summary"]:
            state = "+".join(str(part) for part in row["state"]) or "none"
            ops.setdefault((state, row["clients"]), {})[row["target"]] = row["operations_per_s"]
        rows = [
            [
                state,
                str(clients),
                *(MarkdownTable.number(values.get(t.value), 1) for t in Target.all()),
            ]
            for (state, clients), values in ops.items()
        ]
        header = ["In place", "Clients", *(f"{t.label} ops/s" for t in Target.all())]
        return MarkdownTable.of(header, rows)

    @staticmethod
    def _faster(medians: dict[tuple[str, Target], float], operation: str) -> str:
        times = {target: medians.get((operation, target)) for target in Target.all()}
        known = {target: value for target, value in times.items() if value is not None}
        if len(known) < len(times):
            return "-"
        fastest = min(known, key=lambda target: known[target])
        slowest = max(known, key=lambda target: known[target])
        if MarkdownTable.factor(known[slowest], known[fastest]) == "same":
            return "about the same"
        return fastest.label
