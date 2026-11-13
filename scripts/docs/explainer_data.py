# ruff: noqa: T201 - a command-line tool: it prints what it wrote

from __future__ import annotations

import argparse
import ast
import json
import re
import statistics
import sys
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
MANIFESTS = ROOT / "data" / "manifests"
OUT = ROOT / "docs" / "explainer" / "assets" / "data.js"
SESSION_NAME = re.compile(r"^\d{4}_\d{2}_\d{2}_\d{6}_level-(?P<level>\d)(?:-s\d+)?_[0-9a-f]+$")
TARGETS = ("mysql", "mongo")
OPERATIONS = [f"R{i}" for i in range(1, 11)] + [f"W{i}" for i in range(1, 5)]
ACCESS = re.compile(
    r"-> ((?:Table scan|Index range scan|Index scan|Covering index lookup|Covering index scan|"
    r"Index lookup|Single-row index lookup|Single-row covering index lookup|"
    r"Rows fetched before execution)[^(]*?)\s+\(.*?rows=([\d.e+]+) loops"
)

Report = dict[str, Any]
Accept = Callable[[Report], bool]
SWEEP_CLIENT_COUNTS = 2


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def median(values: list[float]) -> float | None:
    return round(statistics.median(values), 3) if values else None


class Shelf:
    def __init__(self) -> None:
        self.finished = {
            folder.name: int(match["level"])
            for folder in MANIFESTS.glob("*/")
            if (match := SESSION_NAME.match(folder.name)) and (folder / "finished").exists()
        }
        self.reports: list[tuple[Path, Report]] = []
        for path in sorted(MANIFESTS.rglob("*.json"), key=lambda p: p.name):
            try:
                report = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            if report.get("session") in self.finished and report.get("status", "succeeded") in (
                "succeeded",
                None,
            ):
                self.reports.append((path, report))

    def session(self, level: int) -> str | None:
        found = sorted(name for name, lvl in self.finished.items() if lvl == level)
        return found[-1] if found else None

    def all(
        self, level: int, kind: str, accept: Accept = lambda _r: True
    ) -> list[tuple[Path, Report]]:
        session = self.session(level)
        return [
            (path, report)
            for path, report in self.reports
            if report.get("session") == session
            and self.kind(path, report) == kind
            and accept(report)
        ]

    def latest(
        self, level: int, kind: str, accept: Accept = lambda _r: True
    ) -> tuple[Path, Report] | None:
        found = self.all(level, kind, accept)
        return found[-1] if found else None

    @staticmethod
    def kind(path: Path, report: Report) -> str:
        if "loads" in report and "stages" in report:
            return "etl"
        if "checks" in report and "kind" not in report:
            return "verify"
        return str(report.get("kind") or path.stem.split("_", 4)[-1])


def params(report: Report) -> Report:
    return report.get("parameters") or {}


def improved(report: Report) -> bool:
    return bool(params(report).get("improvements"))


def labeled(report: Report) -> bool:
    return bool(params(report).get("label"))


def source(path: Path, report: Report | None = None) -> Report:
    return {"file": rel(path), "session": (report or {}).get("session", "")}


def etl(shelf: Shelf) -> Report:
    transform = (
        shelf.latest(2, "etl", lambda r: bool(r.get("gates")))
        or shelf.latest(1, "etl", lambda r: bool(r.get("gates")))
        or shelf.latest(0, "etl", lambda r: bool(r.get("gates")))
    )
    raw: dict[str, int] = {}
    gates: list[Report] = []
    if transform:
        for gate in transform[1]["gates"]:
            for result in gate["results"]:
                gates.append({"gate": gate["gate"], **result})
                found = re.match(r"not_empty\(raw_(\w+)\)", result["check"])
                if found:
                    raw[found[1]] = int(result["detail"].split(":")[1])
    loads: dict[str, list[float]] = defaultdict(list)
    rows: dict[str, dict[str, int]] = {}
    first: dict[str, float] = {}
    load_reports = (
        shelf.all(2, "etl", lambda r: bool(r.get("loads")))
        or shelf.all(1, "etl", lambda r: bool(r.get("loads")))
        or shelf.all(0, "etl", lambda r: bool(r.get("loads")))
    )
    for _path, report in load_reports:
        for load in report["loads"]:
            seconds = load["elapsed_ns"] / 1e9
            loads[load["target"]].append(seconds)
            first.setdefault(load["target"], round(seconds, 2))
            rows[load["target"]] = load["rows_written"]
    return {
        "raw": raw,
        "clean": {a["name"]: a["rows"] for a in transform[1]["artifacts"]} if transform else {},
        "transformers": transform[1]["transformers"] if transform else [],
        "gates": gates,
        "rows_written": rows,
        "load_seconds": {
            target: {"first": first.get(target), "median": median(values), "n": len(values)}
            for target, values in loads.items()
        },
        "batch_sizes": transform[1].get("batch_sizes") if transform else {},
        "source": list(
            {
                src["file"]: src
                for src in (
                    source(p, r) for p, r in ([transform] if transform else []) + load_reports[:1]
                )
            }.values()
        ),
    }


def verify(shelf: Shelf) -> Report:
    for level in (2, 3, 1, 0):
        found = shelf.latest(level, "verify")
        if found:
            path, report = found
            return {
                "checks": report["checks"],
                "passed": report["passed"],
                "source": source(path, report),
            }
    return {}


def time_summary(report: Report) -> dict[str, dict[str, Report]]:
    out: dict[str, dict[str, Report]] = defaultdict(dict)
    for row in report["summary"]:
        out[row["operation"]][row["target"]] = {
            "p50": round(row["p50_ms"], 3),
            "p95": round(row["p95_ms"], 3) if row.get("p95_ms") is not None else None,
            "cpu": round(row["database_cpu_ms"], 3) if row.get("database_cpu_ms") else None,
            "runs": row.get("runs"),
        }
    return out


def times(shelf: Shelf) -> Report:
    out: Report = {}
    for state, accept in (
        ("before", lambda r: not improved(r) and not labeled(r)),
        ("after", lambda r: improved(r) and not labeled(r)),
        ("every_group", lambda r: params(r).get("label") == "every-group"),
    ):
        for level in (3, 2, 1, 0):
            found = shelf.latest(level, "time", accept)
            if found:
                out[state] = {"ops": time_summary(found[1]), "source": source(*found)}
                break
    seed = shelf.latest(5, "time", lambda r: r.get("sample_seed") not in (None, 42))
    if seed:
        out["seed"] = {
            "seed": seed[1]["sample_seed"],
            "center": (seed[1].get("parameters") or {}).get("inputs", {}).get("center")
            or seed[1].get("inputs", {}).get("center"),
            "ops": time_summary(seed[1]),
            "source": source(*seed),
        }
    return out


def mysql_first_step(plan: list[str]) -> Report:
    text = "\n".join(plan)
    found = ACCESS.search(text)
    top = re.search(r"actual time=[\d.e-]+\.\.([\d.e-]+)", text)
    return {
        "step": found[1].strip() if found else "",
        "rows": float(found[2]) if found else None,
        "ms": float(top[1]) if top else None,
        "statements": len(plan),
        "text": plan,
    }


def plans(shelf: Shelf) -> Report:
    out: Report = {}
    for state, kind in (("before", "plans-baseline"), ("after", "plans-optimized")):
        found = shelf.latest(3, kind) or shelf.latest(2, kind) or shelf.latest(1, kind)
        if not found:
            continue
        path, report = found
        out[state] = {
            "mysql": {op: mysql_first_step(p) for op, p in report.get("mysql", {}).items()},
            "mongo": report.get("mongo", {}),
            "inputs": report.get("inputs"),
            "source": source(path, report),
        }
    return out


def storage(shelf: Shelf) -> Report:
    out: Report = {}
    for state, kind in (("before", "storage-baseline"), ("after", "storage-optimized")):
        found = shelf.latest(3, kind) or shelf.latest(2, kind) or shelf.latest(1, kind)
        if found:
            out[state] = {"sizes": found[1].get("sizes"), "source": source(*found)}
    return out


def concurrency_rows(report: Report) -> dict[str, dict[str, Report]]:
    cells: dict[tuple[str, int], list[Report]] = defaultdict(list)
    for result in report.get("results", []):
        if result.get("measured"):
            cells[(result["target"], result["clients"])].append(result)
    out: dict[str, dict[str, Report]] = defaultdict(dict)
    for (target, clients), results in sorted(cells.items()):
        kinds: dict[str, list[Report]] = defaultdict(list)
        for result in results:
            for row in result.get("by_kind", []):
                kinds[row["kind"]].append(row)
        conflicts = [
            1000
            * (
                (r["contention"].get("lock_waits") or 0)
                + (r["contention"].get("retried_transactions") or 0)
            )
            / max(r["operations"], 1)
            for r in results
        ]
        out[target][str(clients)] = {
            "ops_per_s": median([r["operations_per_s"] for r in results]),
            "conflicts_per_1k": median(conflicts),
            "mismatches": sum(r.get("total_mismatches") or 0 for r in results),
            "errors": sum(r.get("errors") or 0 for r in results),
            "db_cpu": median(
                [r["database_cpu_cores"] for r in results if r.get("database_cpu_cores")]
            ),
            "client_bound": sum(bool(r.get("client_bound")) for r in results),
            "blocks": len(results),
            "by_kind": {
                kind: {
                    "p50": median([r["p50_ms"] for r in rows]),
                    "p95": median([r["p95_ms"] for r in rows]),
                }
                for kind, rows in sorted(kinds.items())
            },
        }
    return out


def concurrency(shelf: Shelf) -> Report:
    out: Report = {}

    def mixed(report: Report) -> bool:
        return bool(params(report).get("read_share", 0.8) > 0)

    wanted: tuple[tuple[str, Accept], ...] = (
        ("before", lambda r: mixed(r) and not improved(r)),
        ("after", lambda r: mixed(r) and improved(r)),
    )
    for state, accept in wanted:
        found = shelf.latest(3, "concurrency", accept) or shelf.latest(2, "concurrency", accept)
        if found:
            out[state] = {"cells": concurrency_rows(found[1]), "source": source(*found)}
    writes_only = shelf.all(5, "concurrency", lambda r: params(r).get("read_share") == 0)
    names = ["full", "no_binlog", "relaxed"]
    out["durability"] = {
        name: {"cells": concurrency_rows(report), "source": source(path, report)}
        for name, (path, report) in zip(names, writes_only, strict=False)
    }
    cores: Report = {}
    for path, report in shelf.all(
        5,
        "concurrency",
        lambda r: improved(r) and len(params(r).get("clients", [])) > SWEEP_CLIENT_COUNTS,
    ):
        cpus = str(report.get("environment", {}).get("db_cpus"))
        cores[cpus] = {"cells": concurrency_rows(report), "source": source(path, report)}
    out["cores"] = cores
    return out


def states(shelf: Shelf, kind: str) -> Report:
    out: Report = {}
    for path, report in shelf.all(3, kind) or shelf.all(2, kind):
        mix = "writes" if params(report).get("read_share") == 0 else "mixed"
        cells: dict[str, dict[str, dict[str, list[float]]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(list))
        )
        for result in report.get("results", []):
            if result.get("measured"):
                state = ",".join(str(s) for s in result.get("state", [])) or "none"
                cells[state][result["target"]][str(result["clients"])].append(
                    result["operations_per_s"]
                )
        out[mix] = {
            "states": {
                state: {t: {c: median(v) for c, v in by_c.items()} for t, by_c in by_t.items()}
                for state, by_t in cells.items()
            },
            "source": source(path, report),
        }
    return out


def batches(shelf: Shelf) -> Report:
    found = shelf.latest(4, "thresholds")
    if not found:
        found = shelf.latest(4, "batch-sizes")
    if not found:
        return {}
    path, report = found
    samples: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    for sample in report.get("batch_samples") or report.get("samples") or []:
        if sample.get("workers", 1) == 1:
            samples[sample["target"]][sample["batch_size"]].append(sample["elapsed_ns"] / 1e9)
    return {
        "medians_s": {
            t: {str(s): median(v) for s, v in sorted(by_s.items())} for t, by_s in samples.items()
        },
        "loads_per_size": max(
            (len(v) for by_s in samples.values() for v in by_s.values()), default=0
        ),
        "source": source(path, report),
    }


def parallel(shelf: Shelf) -> Report:
    candidates = shelf.all(4, "ingestion")
    if not candidates:
        return {}
    path, report = max(
        candidates, key=lambda item: len({s["workers"] for s in item[1].get("samples", [])})
    )
    cells: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    for sample in report.get("samples", []):
        if sample.get("measured"):
            cells[sample["target"]][sample["workers"]].append(sample["elapsed_ns"] / 1e9)
    return {
        "medians_s": {
            t: {str(w): median(v) for w, v in sorted(by_w.items())} for t, by_w in cells.items()
        },
        "runs": {t: {str(w): len(v) for w, v in sorted(by_w.items())} for t, by_w in cells.items()},
        "source": source(path, report),
    }


RUNNERS = ("scripts/run.sh", "scripts/extras/levels.sh")
MAKEFILES = ("Makefile", *sorted(f"make/{p.name}" for p in (ROOT / "make").glob("*.mk")))
STEP_LINE = re.compile(r'^\s*step\s+"?(?P<name>[\w-]+)"?\s+(?P<command>.+?)\s*$')
FUNCTION_LINE = re.compile(r"^(?P<name>\w+)\(\)\s*\{")
VARIABLE_LINE = re.compile(r'^(?P<name>[A-Z][A-Z0-9_]*)="(?P<value>[^"]*)"\s*$')
ARRAY_LINE = re.compile(r"^\s*local\s+(?P<name>\w+)=\((?P<value>[^)]*)\)\s*$")
LEVEL_NOTE = re.compile(r"^#\s{3}(?P<level>\d)\s{2}(?P<text>.+)$")
NOTE_MORE = re.compile(r"^#\s{6,}(?P<text>.+)$")
PROGRESS_LINE = re.compile(
    r"^(?:(?P<date>\d{4}-\d{2}-\d{2}) )?(?P<time>\d{2}:\d{2}:\d{2})\s+"
    r"(?P<event>start|done|failed|skip)\s+(?P<step>[\w-]+)"
)
MAKE_TARGET = re.compile(r"^(?P<target>[a-zA-Z0-9_-]+):(?!=)(?P<rest>.*)$")
RECIPE_RELDOC = re.compile(r"\breldoc\s+(?P<command>[a-z][\w-]*)")
RECIPE_MAKE = re.compile(r"\$\(MAKE\)\s+(?P<targets>[\w\s-]+)")
STEP_MAKE = re.compile(r"\bmake\s+(?P<target>[a-z][\w-]*)")
COMMAND_OF_KIND = {
    "etl": "etl",
    "verify": "verify",
    "time": "time",
    "answers": "answers",
    "concurrency": "bench-concurrency",
    "indexes": "bench-indexes",
    "improvements": "bench-improvements",
    "storage-baseline": "storage",
    "storage-optimized": "storage",
    "plans-baseline": "plans",
    "plans-optimized": "plans",
    "settle": "settle",
    "thresholds": "bench-batches",
    "batch-sizes": "bench-batches",
    "ingestion": "bench-ingest",
}
CHAIN_DEPTH = 3
CHAIN_WIDTH = 12
MEGABYTE = 1_000_000
HEADLINE_CLIENTS = 8


def shell_lines(file: str) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    pending: tuple[int, str] | None = None
    for number, line in enumerate((ROOT / file).read_text(encoding="utf-8").splitlines(), 1):
        pending = (pending[0], pending[1] + " " + line.strip()) if pending else (number, line)
        if not pending[1].rstrip().endswith("\\"):
            out.append(pending)
            pending = None
        else:
            pending = (pending[0], pending[1].rstrip()[:-1].rstrip())
    return out


class Runner:
    def __init__(self) -> None:
        self.functions: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
        self.variables: dict[str, str] = {}
        self.notes: dict[str, str] = {}
        for file in RUNNERS:
            current = ""
            note = ""
            for number, line in shell_lines(file):
                if found := LEVEL_NOTE.match(line):
                    note = found["level"]
                    self.notes[note] = found["text"].strip()
                    continue
                if note and (more := NOTE_MORE.match(line)):
                    self.notes[note] += " " + more["text"].strip()
                    continue
                note = ""
                if found := FUNCTION_LINE.match(line):
                    current = found["name"]
                elif line.startswith("}"):
                    current = ""
                elif found := VARIABLE_LINE.match(line):
                    self.variables[found["name"]] = found["value"]
                elif found := ARRAY_LINE.match(line):
                    self.variables[f"{{{found['name']}[@]}}"] = found["value"]
                elif current:
                    self.functions[current].append((file, number, line.strip()))

    def steps(self, function: str, results: str) -> list[Report]:
        out: list[Report] = []
        for file, number, line in self.functions.get(function, []):
            if line in self.functions:
                out.extend(self.steps(line, results))
            elif found := STEP_LINE.match(line):
                out.append(
                    {
                        "name": found["name"],
                        "command": self.expand(found["command"], results),
                        "script": {"file": file, "line": number},
                    }
                )
        return out

    def expand(self, command: str, results: str) -> str:
        text = re.sub(r'"\$\{(\w+)\[@\]\}"', r"${\1[@]}", command)
        for name, value in sorted(self.variables.items(), key=lambda item: -len(item[0])):
            text = text.replace(f"${name}", value)
        session = results.rsplit("/", 1)[-1]
        text = text.replace("$SESSION_NAME", session)
        text = re.sub(r"\$\{RUNS:-(\d+)\}", r"\1", text)
        text = re.sub(r"\$\{RUNS:\+[^}]*\}", "", text)
        return re.sub(r"\s+", " ", text.replace('""', "")).strip()

    def level(self, number: int, results: str) -> list[Report]:
        steps = self.steps(f"level_{number}", results)
        steps += self.steps("whole_level", results)[-1:]
        return steps


def make_targets() -> Report:
    out: Report = {}
    for file in MAKEFILES:
        current: Report | None = None
        for number, line in enumerate((ROOT / file).read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("\t") and current is not None:
                recipe = line.strip()
                for nested in RECIPE_MAKE.finditer(recipe):
                    current["runs"] += [{"make": t} for t in nested["targets"].split()]
                if command := RECIPE_RELDOC.search(recipe):
                    current["runs"].append({"reldoc": command["command"]})
                elif not RECIPE_MAKE.search(recipe):
                    current["runs"].append({"shell": recipe})
                continue
            current = None
            target = MAKE_TARGET.match(line)
            if target and not line.startswith((".", "export")) and "##" in target["rest"]:
                help_text = target["rest"].split("##", 1)[1].lstrip("!").strip()
                current = {"file": file, "line": number, "help": help_text, "runs": []}
                out[target["target"]] = current
    return out


def module_file(module: str) -> Path:
    return ROOT / "src" / Path(*module.split(".")).with_suffix(".py")


def runtime_imports(tree: ast.Module) -> dict[str, str]:
    out: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("reldoc."):
            for alias in node.names:
                out[alias.asname or alias.name] = str(node.module)
    return out


def class_node(tree: ast.Module, name: str) -> ast.ClassDef | None:
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == name:
            return node
    return None


def used_names(node: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def layer_of(module: str) -> str:
    parts = module.split(".")
    return parts[1] if len(parts) > 1 else parts[0]


def worth_showing(name: str, module: str) -> bool:
    plumbing = (".dtos.", ".enums.", ".errors.", ".config.", ".logs.", ".abstracts.")
    return not name.endswith(("Dto", "Error")) and not any(p in module + "." for p in plumbing)


def command_chain() -> Report:
    classes: Report = {}

    def visit(name: str, module: str, depth: int) -> None:
        if name in classes or not module_file(module).exists():
            return
        tree = ast.parse(module_file(module).read_text(encoding="utf-8"))
        node = class_node(tree, name)
        if node is None:
            return
        imports = runtime_imports(tree)
        uses = sorted(n for n in used_names(node) & imports.keys() if worth_showing(n, imports[n]))[
            :CHAIN_WIDTH
        ]
        classes[name] = {
            "file": rel(module_file(module)),
            "line": node.lineno,
            "layer": layer_of(module) if not module.startswith("reldoc.extras.") else "extras",
            "uses": uses if depth < CHAIN_DEPTH else [],
        }
        if depth < CHAIN_DEPTH:
            for used in uses:
                visit(used, imports[used], depth + 1)

    commands: Report = {}
    for path in sorted((ROOT / "src" / "reldoc").rglob("*Command.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            values = {
                t.id: s.value.value
                for s in node.body
                if isinstance(s, ast.Assign) and isinstance(s.value, ast.Constant)
                for t in s.targets
                if isinstance(t, ast.Name)
            }
            run = next(
                (s for s in node.body if isinstance(s, ast.FunctionDef) and s.name == "run"), None
            )
            if "name" not in values or run is None:
                continue
            imports = runtime_imports(tree)
            calls = sorted(
                n for n in used_names(node) & imports.keys() if worth_showing(n, imports[n])
            )
            module = ".".join(path.relative_to(ROOT / "src").with_suffix("").parts)
            commands[str(values["name"])] = {
                "class": node.name,
                "file": rel(path),
                "line": node.lineno,
                "run_line": run.lineno,
                "help": str(values.get("help", "")),
                "layer": "extras" if module.startswith("reldoc.extras.") else "console",
                "calls": [c for c in calls if not imports[c].startswith("reldoc.console.")],
            }
            for call in commands[str(values["name"])]["calls"]:
                visit(call, imports[call], 1)
    kernel = ROOT / "src" / "reldoc" / "console" / "Kernel.py"
    kernel_node = class_node(ast.parse(kernel.read_text(encoding="utf-8")), "Kernel")
    kernel_line = kernel_node.lineno if kernel_node else 1
    return {
        "kernel": {"file": rel(kernel), "line": kernel_line},
        "registry": {"file": "src/reldoc/console/__init__.py"},
        "commands": commands,
        "classes": classes,
    }


def megabytes(value: float | None) -> str:
    return "-" if value is None else f"{value / MEGABYTE:.1f} MB"


def per_target(values: dict[str, Any], render: Callable[[Any], str]) -> str:
    return " · ".join(f"{t} {render(values[t])}" for t in TARGETS if t in values)


def etl_headline(report: Report) -> list[list[str]]:
    out: list[list[str]] = []
    if report.get("gates"):
        passed = sum(r["passed"] for g in report["gates"] for r in g["results"])
        total = sum(len(g["results"]) for g in report["gates"])
        out.append(["gate checks", f"{passed} of {total} passed"])
        arts = {a["name"]: a["rows"] for a in report.get("artifacts", [])}
        if "ratings" in arts:
            out.append(["clean tables", f"{len(arts)}; ratings {arts['ratings']:,}"])
    by_target: dict[str, list[float]] = defaultdict(list)
    rows: dict[str, int] = {}
    for load in report.get("loads") or []:
        by_target[load["target"]].append(load["elapsed_ns"] / 1e9)
        rows[load["target"]] = sum(load["rows_written"].values())
    if by_target:
        out.append(["rows loaded", per_target(rows, lambda v: f"{v:,}")])
        rounds = max(len(v) for v in by_target.values())
        label = "load time" if rounds == 1 else f"load time, median of {rounds}"
        out.append([label, per_target(by_target, lambda v: f"{statistics.median(v):.1f} s")])
    return out


def verify_headline(report: Report) -> list[list[str]]:
    checks = report.get("checks", [])
    return [["checks", f"{sum(c['passed'] for c in checks)} of {len(checks)} passed"]]


def time_headline(report: Report) -> list[list[str]]:
    p = params(report)
    state = "after tuning" if p.get("improvements") else "before tuning"
    out = [["runs", f"{p.get('runs')} per operation, warm-up {p.get('warmup')}, {state}"]]
    ops = time_summary(report)
    out += [
        [f"{op} median", per_target(ops[op], lambda v: f"{v['p50']:.2f} ms")]
        for op in ("R6", "R9", "W1")
        if op in ops
    ]
    return out


def answers_headline(report: Report) -> list[list[str]]:
    same = "all the same" if report.get("all_same") else "some differ"
    return [["answers", f"{len(report.get('answers') or [])} queries, {same}"]]


def storage_headline(report: Report) -> list[list[str]]:
    sizes = report.get("sizes") or {}
    return [
        ["data", per_target(sizes, lambda v: megabytes(v.get("data_bytes")))],
        ["indexes", per_target(sizes, lambda v: megabytes(v.get("index_bytes")))],
    ]


def plans_headline(report: Report) -> list[list[str]]:
    mysql = report.get("mysql") or {}
    out = [["plans kept", f"{len(mysql)} reads per database"]]
    if "R9" in mysql:
        out.append(["MySQL R9 starts with", mysql_first_step(mysql["R9"])["step"]])
    return out


def concurrency_headline(report: Report) -> list[list[str]]:
    cells = concurrency_rows(report)
    clients: list[int] = params(report).get("clients", [])
    top = str(HEADLINE_CLIENTS if HEADLINE_CLIENTS in clients else max(clients, default=1))
    at_top = {t: cells[t][top] for t in cells if top in cells[t]}
    mismatches = sum(c["mismatches"] for t in cells.values() for c in t.values())
    return [
        ["clients", ", ".join(str(c) for c in clients)],
        [f"ops/s at {top} clients", per_target(at_top, lambda v: f"{v['ops_per_s']:,.0f}")],
        ["mismatches", str(mismatches)],
    ]


def states_headline(report: Report) -> list[list[str]]:
    mix = "writes only" if params(report).get("read_share") == 0 else "80% reads"
    found = {
        ",".join(str(s) for s in r.get("state", [])) or "none" for r in report.get("results", [])
    }
    return [["states measured", f"{len(found)}, {mix}"]]


def settle_headline(report: Report) -> list[list[str]]:
    p = params(report)
    return [["settled", f"{p.get('minutes')} min, {p.get('clients')} clients, not counted"]]


def batches_headline(report: Report) -> list[list[str]]:
    sizes: list[int] = params(report).get("batch_sizes", [])
    chosen = f"mysql {report.get('batch_size_mysql')} · mongo {report.get('batch_size_mongo')}"
    return [
        ["batch sizes tried", f"{len(sizes)}, from {min(sizes)} to {max(sizes)}"],
        ["chosen", chosen],
    ]


def ingestion_headline(report: Report) -> list[list[str]]:
    best: dict[str, str] = {}
    for row in report.get("summary") or []:
        best[row["target"]] = f"{row['speedup']:.2f} times with {row['workers']} workers"
    return [["speed-up at the most workers", per_target(best, str)]]


def builds_headline(report: Report) -> list[list[str]]:
    builds = report.get("build_seconds_by_group") or {}
    return [["build all six groups", per_target(builds, lambda v: f"{sum(v.values()):.2f} s")]]


HEADLINES: dict[str, Callable[[Report], list[list[str]]]] = {
    "etl": etl_headline,
    "verify": verify_headline,
    "time": time_headline,
    "answers": answers_headline,
    "storage-baseline": storage_headline,
    "storage-optimized": storage_headline,
    "plans-baseline": plans_headline,
    "plans-optimized": plans_headline,
    "concurrency": concurrency_headline,
    "indexes": states_headline,
    "improvements": states_headline,
    "settle": settle_headline,
    "thresholds": batches_headline,
    "batch-sizes": batches_headline,
    "ingestion": ingestion_headline,
    "index-builds": builds_headline,
}


def headline(kind: str, report: Report) -> list[list[str]]:
    found = HEADLINES.get(kind)
    return found(report) if found else []


def progress(session: str) -> list[Report]:
    log = MANIFESTS / session / "progress.log"
    if not log.exists():
        return []
    day = date.fromisoformat(session[:10].replace("_", "-"))
    last: datetime | None = None
    started: dict[str, datetime] = {}
    out: list[Report] = []
    for line in log.read_text(encoding="utf-8").splitlines():
        found = PROGRESS_LINE.match(line)
        if not found:
            continue
        clock = time.fromisoformat(found["time"])
        if found["date"]:
            moment = datetime.combine(date.fromisoformat(found["date"]), clock, tzinfo=UTC)
        else:
            moment = datetime.combine(day, clock, tzinfo=UTC)
            if last and moment < last:
                day += timedelta(days=1)
                moment += timedelta(days=1)
        last = moment
        if found["event"] == "start":
            started[found["step"]] = moment
        elif found["event"] == "done" and found["step"] in started:
            begin = started.pop(found["step"])
            out.append({"name": found["step"], "start": begin, "end": moment})
    return out


def report_moment(path: Path) -> datetime | None:
    try:
        return datetime.strptime(path.name[:17], "%Y_%m_%d_%H%M%S").replace(tzinfo=UTC)
    except ValueError:
        return None


def levels(shelf: Shelf, runner: Runner) -> Report:
    out: Report = {}
    for number in range(6):
        session = shelf.session(number)
        if session is None:
            continue
        results = f"data/results/{session}"
        today = {s["name"]: s for s in runner.level(number, results)}
        reports = [
            (path, report, report_moment(path))
            for path, report in shelf.reports
            if report.get("session") == session
        ]
        steps: list[Report] = []
        for ran in progress(session):
            produced = [
                {
                    "file": rel(path),
                    "kind": shelf.kind(path, report),
                    "values": headline(shelf.kind(path, report), report),
                }
                for path, report, moment in reports
                if moment and ran["start"] <= moment <= ran["end"]
            ]
            script = today.get(ran["name"])
            step: Report = {
                "name": ran["name"],
                "start": ran["start"].strftime("%H:%M:%S"),
                "seconds": int((ran["end"] - ran["start"]).total_seconds()),
                "reports": produced,
                "in_script": script is not None,
            }
            if script:
                step["command"] = script["command"]
                step["script"] = script["script"]
                target = STEP_MAKE.search(script["command"])
                step["make"] = target["target"] if target else None
            else:
                kinds = [r["kind"] for r in produced]
                step["inferred"] = sorted(
                    {COMMAND_OF_KIND[k] for k in kinds if k in COMMAND_OF_KIND}
                )
            steps.append(step)
        ran_names = {s["name"] for s in steps}
        files = sorted(
            rel(p) for p in (ROOT / "data" / "results").glob(f"{session}*") if p.is_file()
        )
        out[str(number)] = {
            "session": session,
            "answers": runner.notes.get(str(number), ""),
            "seconds": sum(s["seconds"] for s in steps),
            "steps": steps,
            "not_run_yet": [s for name, s in today.items() if name not in ran_names],
            "results": [{"file": f} for f in files],
        }
    return out


EXCERPTS: dict[str, tuple[str, str]] = {
    "sql.NEARBY_GENRES": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries.NEARBY_GENRES",
    ),
    "sql.NEARBY_PAIRS": ("src/reldoc/workload/mysql/MySQLQueries.py", "MySQLQueries.NEARBY_PAIRS"),
    "sql.RATINGS_PER_YEAR": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries.RATINGS_PER_YEAR",
    ),
    "sql.FAVORITE_GENRES": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries.FAVORITE_GENRES",
    ),
    "sql.USER_HISTORY": ("src/reldoc/workload/mysql/MySQLQueries.py", "MySQLQueries.USER_HISTORY"),
    "sql.FILMOGRAPHY": ("src/reldoc/workload/mysql/MySQLQueries.py", "MySQLQueries.FILMOGRAPHY"),
    "sql.MOVIE_PAGE": ("src/reldoc/workload/mysql/MySQLQueries.py", "MySQLQueries.MOVIE_PAGE"),
    "sql.search_movies": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries.search_movies",
    ),
    "mongo.nearby_genres": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines.nearby_genres",
    ),
    "mongo.nearby_pairs": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines.nearby_pairs",
    ),
    "mongo.ratings_per_year": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines.ratings_per_year",
    ),
    "mongo.favorite_genres": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines.favorite_genres",
    ),
    "mongo.user_history": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines.user_history",
    ),
    "mongo.filmography": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines.filmography",
    ),
    "write.mysql.rate_movie": (
        "src/reldoc/workload/mysql/MySQLMovieWriter.py",
        "MySQLMovieWriter.rate_movie",
    ),
    "write.mysql.transaction": (
        "src/reldoc/workload/mysql/MySQLMovieWriter.py",
        "MySQLMovieWriter._transaction",
    ),
    "write.mongo.rate_movie": (
        "src/reldoc/workload/mongo/MongoMovieWriter.py",
        "MongoMovieWriter.rate_movie",
    ),
    "write.mongo.transaction": (
        "src/reldoc/workload/mongo/MongoMovieWriter.py",
        "MongoMovieWriter._transaction",
    ),
    "etl.write_levels": (
        "src/reldoc/framework/etl/batches/BatchWriter.py",
        "BatchWriter._write_in_parallel",
    ),
    "etl.sampler": ("src/reldoc/ratings/etl/UserSampler.py", "UserSampler"),
    "etl.mysql_create": (
        "src/reldoc/ingestion/mysql/MySQLLoader.py",
        "MySQLLoader._create_schema",
    ),
    "etl.mongo_create": (
        "src/reldoc/ingestion/mongo/MongoLoader.py",
        "MongoLoader._create_schema",
    ),
    "etl.mongo_options": ("src/reldoc/ingestion/mongo/MongoSchema.py", "MongoSchema.options"),
    "etl.clean_checks": (
        "src/reldoc/ingestion/pipeline/QualityRules.py",
        "QualityRules.clean_checks",
    ),
    "etl.driver_rows": ("src/reldoc/framework/etl/steps/DriverRows.py", "DriverRows.of"),
    "etl.mysql_write": ("src/reldoc/ingestion/mysql/MySQLLoader.py", "MySQLLoader._write"),
    "etl.mongo_write": ("src/reldoc/ingestion/mongo/MongoLoader.py", "MongoLoader._write"),
    "etl.timed_load": ("src/reldoc/framework/etl/pipeline/Pipeline.py", "Pipeline._load"),
    "verify.checks": (
        "src/reldoc/ingestion/verify/DatabaseVerifier.py",
        "DatabaseVerifier.verify",
    ),
    "index.catalog": ("src/reldoc/tuning/indexes/IndexCatalog.py", "IndexCatalog.KEPT"),
    "index.set_groups": (
        "src/reldoc/tuning/indexes/abstracts/IndexManagerBase.py",
        "IndexManagerBase.set_groups",
    ),
    "mongo.movie_search": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines.movie_search",
    ),
    "mongo.top_movies": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines.top_movies..ranked_by_computed_average",
    ),
    "mongo.reader_search": (
        "src/reldoc/workload/mongo/MongoMovieReader.py",
        "MongoMovieReader.search_movies..top_movies_by_genre",
    ),
    "mongo.find_and_rank": (
        "src/reldoc/workload/mongo/MongoMovieReader.py",
        "MongoMovieReader._find_movies.._ranked_by_average",
    ),
    "mongo.user_stats": (
        "src/reldoc/workload/mongo/MongoMovieReader.py",
        "MongoMovieReader.user_stats",
    ),
    "mongo.movie_page": (
        "src/reldoc/workload/mongo/MongoMovieReader.py",
        "MongoMovieReader.movie_page",
    ),
    "mongo.join_and_radius": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines._join_movies.._within_radius",
    ),
    "mongo.totals_change": (
        "src/reldoc/workload/mongo/MongoPipelines.py",
        "MongoPipelines.movie_totals_change",
    ),
    "sql.ranked_by_average": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries._ranked_by_average",
    ),
    "sql.top_movies_by_genre": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries.top_movies_by_genre",
    ),
    "sql.user_totals": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries.USER_TOTALS..FAVORITE_GENRES",
    ),
    "sql.four_statements": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries.MOVIE..DIRECTORS",
    ),
    "sql.reader_movie_page": (
        "src/reldoc/workload/mysql/MySQLMovieReader.py",
        "MySQLMovieReader.movie_page",
    ),
    "sql.nearby_params": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries._nearby_params",
    ),
    "sql.write_statements": (
        "src/reldoc/workload/mysql/MySQLQueries.py",
        "MySQLQueries.ADJUST_MOVIE_TOTALS..DELETE_USER",
    ),
    "model.nearby_base": (
        "src/reldoc/workload/model/queries/abstracts/NearbyQueryBase.py",
        "NearbyQueryBase",
    ),
    "plans.operations": (
        "src/reldoc/tuning/plans/PlannedOperations.py",
        "PlannedOperations",
    ),
    "plans.inputs": (
        "src/reldoc/tuning/plans/PlanInputsFinder.py",
        "PlanInputsFinder",
    ),
    "answers.plain": (
        "src/reldoc/benchmark/answers/PlainValue.py",
        "PlainValue",
    ),
    "answers.run": (
        "src/reldoc/benchmark/answers/QueryAnswers.py",
        "QueryAnswers.run",
    ),
    "mysql.update_rating": (
        "src/reldoc/workload/mysql/MySQLMovieWriter.py",
        "MySQLMovieWriter.update_rating",
    ),
    "mysql.delete_rating": (
        "src/reldoc/workload/mysql/MySQLMovieWriter.py",
        "MySQLMovieWriter.delete_rating",
    ),
    "mysql.delete_user": (
        "src/reldoc/workload/mysql/MySQLMovieWriter.py",
        "MySQLMovieWriter.delete_user",
    ),
    "mysql.adjust_totals": (
        "src/reldoc/workload/mysql/MySQLMovieWriter.py",
        "MySQLMovieWriter._is_conflict.._locked_rating",
    ),
    "mongo.update_rating": (
        "src/reldoc/workload/mongo/MongoMovieWriter.py",
        "MongoMovieWriter.update_rating",
    ),
    "mongo.delete_rating": (
        "src/reldoc/workload/mongo/MongoMovieWriter.py",
        "MongoMovieWriter.delete_rating",
    ),
    "mongo.delete_user": (
        "src/reldoc/workload/mongo/MongoMovieWriter.py",
        "MongoMovieWriter.delete_user",
    ),
    "mongo.subtract": (
        "src/reldoc/workload/mongo/MongoMovieWriter.py",
        "MongoMovieWriter._subtract_from_movies",
    ),
    "mongo.adjust_totals": (
        "src/reldoc/workload/mongo/MongoMovieWriter.py",
        "MongoMovieWriter._raise_if_invalid.._location_of",
    ),
    "mongo.replace_remove": (
        "src/reldoc/workload/mongo/MongoMovieWriter.py",
        "MongoMovieWriter._replace_rating.._rating_of",
    ),
    "retry.policy": (
        "src/reldoc/workload/mysql/RetryPolicy.py",
        "RetryPolicy",
    ),
    "retry.codes": (
        "src/reldoc/workload/mysql/enums/MySQLErrorCode.py",
        "MySQLErrorCode",
    ),
    "console.run": ("src/reldoc/console/__init__.py", "run"),
    "kernel.parser": ("src/reldoc/console/Kernel.py", "Kernel.build_parser"),
    "kernel.run": ("src/reldoc/console/Kernel.py", "Kernel.run"),
    "command.base": ("src/reldoc/console/abstracts/CommandBase.py", "CommandBase"),
    "etl.command": ("src/reldoc/console/data/ETLCommand.py", "ETLCommand.run"),
    "etl.builder": (
        "src/reldoc/ingestion/pipeline/PipelineIngestionBuilder.py",
        "PipelineIngestionBuilder.build",
    ),
    "etl.builder_loaders": (
        "src/reldoc/ingestion/pipeline/PipelineIngestionBuilder.py",
        "PipelineIngestionBuilder._loaders",
    ),
    "etl.pipeline_init": ("src/reldoc/framework/etl/pipeline/Pipeline.py", "Pipeline.__init__"),
    "etl.pipeline_run": ("src/reldoc/framework/etl/pipeline/Pipeline.py", "Pipeline.run"),
    "etl.run_stages": ("src/reldoc/framework/etl/pipeline/Pipeline.py", "Pipeline._run_stages"),
    "etl.round_order": ("src/reldoc/framework/etl/pipeline/Pipeline.py", "Pipeline._round_order"),
    "etl.extract": ("src/reldoc/framework/etl/pipeline/Pipeline.py", "Pipeline._extract"),
    "etl.transform": ("src/reldoc/framework/etl/pipeline/Pipeline.py", "Pipeline._transform"),
    "etl.extract_and_transform": (
        "src/reldoc/framework/etl/pipeline/Pipeline.py",
        "Pipeline._extract_and_transform",
    ),
    "etl.iloader": ("src/reldoc/framework/etl/contracts/ILoader.py", "ILoader"),
    "etl.itransformer": ("src/reldoc/framework/etl/contracts/ITransformer.py", "ITransformer"),
    "etl.iextractor": ("src/reldoc/framework/etl/contracts/IExtractor.py", "IExtractor"),
    "etl.loader_base": ("src/reldoc/ingestion/batch/BatchLoaderBase.py", "BatchLoaderBase"),
    "etl.mysql_loader": ("src/reldoc/ingestion/mysql/MySQLLoader.py", "MySQLLoader"),
    "etl.mongo_loader": ("src/reldoc/ingestion/mongo/MongoLoader.py", "MongoLoader"),
    "etl.load_plan_base": ("src/reldoc/ingestion/batch/LoadPlanBase.py", "LoadPlanBase"),
    "etl.mysql_plan": ("src/reldoc/ingestion/mysql/MySQLLoadPlan.py", "MySQLLoadPlan"),
    "etl.batch_levels": (
        "src/reldoc/framework/etl/batches/BatchWriter.py",
        "BatchWriter.write_levels",
    ),
    "etl.keep_tables": (
        "src/reldoc/framework/etl/steps/KeepTablesTransformer.py",
        "KeepTablesTransformer",
    ),
    "etl.gate": ("src/reldoc/framework/etl/quality/QualityGate.py", "QualityGate"),
    "etl.check_base": (
        "src/reldoc/framework/etl/quality/abstracts/QualityCheckBase.py",
        "QualityCheckBase",
    ),
    "etl.ri_check": (
        "src/reldoc/framework/etl/quality/ReferentialIntegrityCheck.py",
        "ReferentialIntegrityCheck.evaluate",
    ),
    "etl.quality_rules": ("src/reldoc/ingestion/pipeline/QualityRules.py", "QualityRules"),
    "etl.parquet_write": ("src/reldoc/framework/etl/parquet/ParquetStore.py", "ParquetStore.write"),
    "etl.manifest_dto": (
        "src/reldoc/framework/etl/manifest/dtos/RunManifestDto.py",
        "RunManifestDto",
    ),
    "etl.sample_transformer": (
        "src/reldoc/ratings/etl/SampleRatingsTransformer.py",
        "SampleRatingsTransformer.transform",
    ),
    "etl.locate": (
        "src/reldoc/ratings/etl/LocateUsersTransformer.py",
        "LocateUsersTransformer.transform",
    ),
    "etl.embed": (
        "src/reldoc/credits/etl/EmbedCreditsSubsetTransformer.py",
        "EmbedCreditsSubsetTransformer.transform",
    ),
    "core.stopwatch": ("src/reldoc/framework/core/bench/Stopwatch.py", "Stopwatch"),
    "core.settings": ("src/reldoc/framework/core/config/Settings.py", "Settings"),
    "core.settings_config": (
        "src/reldoc/framework/core/config/SettingsConfig.py",
        "SettingsConfig.create",
    ),
    "core.app_settings": ("src/reldoc/framework/core/config/AppSettings.py", "AppSettings"),
    "core.mysql_settings": ("src/reldoc/framework/core/config/MySQLSettings.py", "MySQLSettings"),
    "core.target": ("src/reldoc/framework/core/config/enums/Target.py", "Target"),
    "core.stage": (
        "src/reldoc/framework/etl/pipeline/enums/PipelineStage.py",
        "PipelineStage",
    ),
    "core.databases_dto": (
        "src/reldoc/framework/infrastructure/connections/dtos/DatabasesDto.py",
        "DatabasesDto",
    ),
    "core.connection_base": (
        "src/reldoc/framework/infrastructure/connections/abstracts/ConnectionBase.py",
        "ConnectionBase",
    ),
    "core.mysql_connection": (
        "src/reldoc/framework/infrastructure/connections/MySQLConnection.py",
        "MySQLConnection._open",
    ),
    "boot.workbench": ("src/reldoc/bootstrap/Workbench.py", "Workbench"),
    "boot.kit_base": ("src/reldoc/bootstrap/abstracts/EngineKitBase.py", "EngineKitBase"),
    "boot.mysql_kit": ("src/reldoc/bootstrap/MySQLEngineKit.py", "MySQLEngineKit"),
    "bench.time_command": ("src/reldoc/console/measure/TimeCommand.py", "TimeCommand.run"),
    "bench.timing_run": (
        "src/reldoc/benchmark/timing/QueryTimingMeasurement.py",
        "QueryTimingMeasurement.run",
    ),
    "bench.timing_call": (
        "src/reldoc/benchmark/timing/QueryTimingMeasurement.py",
        "QueryTimingMeasurement._call",
    ),
    "bench.timed_steps": ("src/reldoc/benchmark/timing/TimedSteps.py", "TimedSteps.of"),
    "bench.balanced": ("src/reldoc/benchmark/scheduling/BalancedOrder.py", "BalancedOrder"),
    "bench.latency": ("src/reldoc/benchmark/measurement/LatencyStats.py", "LatencyStats"),
    "bench.report": ("src/reldoc/benchmark/reporting/MeasurementReport.py", "MeasurementReport"),
    "bench.state_schedule": (
        "src/reldoc/benchmark/scheduling/StateSchedule.py",
        "StateSchedule.build",
    ),
    "bench.cumulative": (
        "src/reldoc/benchmark/states/abstracts/StateChangeBase.py",
        "StateChangeBase.cumulative",
    ),
    "bench.client_mix": (
        "src/reldoc/benchmark/concurrency/SimulatedClient.py",
        "SimulatedClient",
    ),
    "bench.movie_picker": ("src/reldoc/benchmark/concurrency/MoviePicker.py", "MoviePicker"),
    "bench.summary_repeat": (
        "src/reldoc/benchmark/summary/ResultsSummary.py",
        "ResultsSummary",
    ),
    "bench.shelf": ("src/reldoc/benchmark/summary/ReportShelf.py", "ReportShelf"),
    "tune.catalog": ("src/reldoc/tuning/indexes/IndexCatalog.py", "IndexCatalog"),
    "tune.set_groups": (
        "src/reldoc/tuning/indexes/abstracts/IndexManagerBase.py",
        "IndexManagerBase.set_groups",
    ),
    "tune.mysql_average": (
        "src/reldoc/tuning/average/MySQLStoredAverage.py",
        "MySQLStoredAverage",
    ),
    "tune.mysql_plans": ("src/reldoc/tuning/plans/MySQLPlanCapture.py", "MySQLPlanCapture"),
    "tune.mongo_explain": (
        "src/reldoc/tuning/plans/MongoExplainSummary.py",
        "MongoExplainSummary",
    ),
    "verify.verifier": ("src/reldoc/ingestion/verify/DatabaseVerifier.py", "DatabaseVerifier"),
    "verify.command": ("src/reldoc/console/data/VerifyCommand.py", "VerifyCommand.run"),
    "work.ireader": ("src/reldoc/workload/contracts/IMovieReader.py", "IMovieReader"),
    "work.iwriter": ("src/reldoc/workload/contracts/IMovieWriter.py", "IMovieWriter"),
    "work.mysql_store": ("src/reldoc/workload/mysql/MySQLMovieStore.py", "MySQLMovieStore"),
    "work.mysql_errors": ("src/reldoc/workload/mysql/enums/MySQLErrorCode.py", "MySQLErrorCode"),
    "tests.naming_roles": ("tests/unit/architecture/test_naming.py", "ROLES"),
    "tests.rollback": (
        "tests/integration/workload/test_writes.py",
        "test_a_rating_by_a_missing_user_leaves_the_movie_totals_untouched..test_a_movie_with_a_missing_person_is_not_created",
    ),
}


def excerpt(file: str, qualname: str) -> Report | None:
    if ".." in qualname:
        head, last = qualname.split("..")
        parent = head.rpartition(".")[0]
        first, final = excerpt(file, head), excerpt(file, f"{parent}.{last}" if parent else last)
        if first is None or final is None:
            return None
        lines = (ROOT / file).read_text(encoding="utf-8").splitlines()
        text = "\n".join(lines[first["line"] - 1 : final["end"]])
        return {"file": file, "line": first["line"], "end": final["end"], "text": text}
    path = ROOT / file
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    parts = qualname.split(".")
    nodes: list[ast.stmt] = list(tree.body)
    found: ast.stmt | None = None
    for depth, name in enumerate(parts):
        found = None
        for node in nodes:
            names: list[str] = []
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                names = [node.name]
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names = [node.target.id]
            elif isinstance(node, ast.Assign):
                names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if name in names:
                found = node
                break
        if found is None:
            return None
        if depth < len(parts) - 1:
            nodes = list(getattr(found, "body", []))
    if found is None:
        return None
    start = min([found.lineno, *(d.lineno for d in getattr(found, "decorator_list", []))])
    end = found.end_lineno or found.lineno
    lines = text.splitlines()[start - 1 : end]
    return {"file": file, "line": start, "end": end, "text": "\n".join(lines)}


def schema_blocks() -> Report:
    sql_path, js_path = ROOT / "schemas/sql/schema.sql", ROOT / "schemas/mongo/collections.js"
    out: Report = {"sql": {}, "mongo": {}}
    if sql_path.exists():
        text = sql_path.read_text(encoding="utf-8")
        for match in re.finditer(r"CREATE TABLE (\w+) \(.*?\n\);", text, flags=re.S):
            line = text[: match.start()].count("\n") + 1
            out["sql"][match[1]] = {"file": rel(sql_path), "line": line, "text": match[0]}
    if js_path.exists():
        text = js_path.read_text(encoding="utf-8")
        for match in re.finditer(r'db\.createCollection\("(\w+)".*?\n\}\);', text, flags=re.S):
            line = text[: match.start()].count("\n") + 1
            out["mongo"][match[1]] = {"file": rel(js_path), "line": line, "text": match[0]}
    for key, path in (("sql_file", sql_path), ("mongo_file", js_path)):
        if path.exists():
            text = path.read_text(encoding="utf-8").rstrip()
            out[key] = {"file": rel(path), "line": 1, "text": text}
    return out


def build() -> Report:
    shelf = Shelf()
    runner = Runner()
    code = {key: excerpt(file, name) for key, (file, name) in EXCERPTS.items()}
    return {
        "generated_by": "scripts/docs/explainer_data.py",
        "sessions": {f"level-{lvl}": shelf.session(lvl) for lvl in range(6)},
        "operations": OPERATIONS,
        "etl": etl(shelf),
        "verify": verify(shelf),
        "times": times(shelf),
        "plans": plans(shelf),
        "storage": storage(shelf),
        "concurrency": concurrency(shelf),
        "indexes": states(shelf, "indexes"),
        "improvements": states(shelf, "improvements"),
        "batches": batches(shelf),
        "parallel": parallel(shelf),
        "code": {
            key: value
            for key, value in {
                **code,
                **{k: text_excerpt(*v) for k, v in TEXT_EXCERPTS.items()},
            }.items()
            if value
        },
        "tests": test_counts(),
        "env": env_names(),
        "schemas": schema_blocks(),
        "levels": levels(shelf, runner),
        "make_targets": make_targets(),
        "command_chain": command_chain(),
    }


TEXT_EXCERPTS: dict[str, tuple[str, str, str | None]] = {
    "sh.step": ("scripts/lib/measure.sh", r"^step\(\) \{", r"^\}"),
    "sh.session": (
        "scripts/lib/measure.sh",
        r"^unfinished_session\(\) \{",
        r"^is_dry_run \|\| mkdir",
    ),
    "sh.level0": ("scripts/run.sh", r"^level_0\(\) \{", r"^\}"),
    "sh.level1": ("scripts/run.sh", r"^level_1\(\) \{", r"^\}"),
    "sh.whole_level": ("scripts/run.sh", r"^whole_level\(\) \{", r"^\}"),
    "sh.code_version": ("scripts/code_version.sh", r"^PATHS=", r"^echo \"\$version\""),
    "mk.rebuild": ("make/data.mk", r"^rebuild:", r"^\S"),
    "mk.load": ("make/data.mk", r"^load:", r"^\S"),
    "mk.time": ("make/measure.mk", r"^time:", r"^\S"),
    "mk.bench": ("Makefile", r"^BENCH", None),
    "mk.level": ("make/run.mk", r"^level-0:", r"^\S"),
    "compose.bench": ("compose.yaml", r"^  bench:", r"^\S"),
    "compose.mysql": ("compose.yaml", r"^  mysql:", r"^  \S"),
    "compose.mongo": ("compose.yaml", r"^  mongo:", r"^  \S"),
    "dockerfile": ("docker/bench/Dockerfile", r"^FROM", None),
}


def text_excerpt(file: str, start: str, end: str | None) -> Report | None:
    path = ROOT / file
    if not path.exists():
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    first = next((i for i, line in enumerate(lines) if re.search(start, line)), None)
    if first is None:
        return None
    if end is None:
        last = first + 1
    else:
        found = next((i for i in range(first + 1, len(lines)) if re.search(end, lines[i])), None)
        last = len(lines) if found is None else found + 1 if lines[found].startswith("}") else found
    body = lines[first:last]
    while body and not body[-1].strip():
        body.pop()
    return {"file": file, "line": first + 1, "text": "\n".join(body)}


def test_counts() -> Report:
    counts: dict[str, int] = {}
    for path in sorted((ROOT / "tests").rglob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        n = sum(
            1
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
        )
        parts = path.relative_to(ROOT / "tests").parts
        kind = parts[0] if parts[0] != "unit" or parts[1] != "architecture" else "architecture"
        counts[kind] = counts.get(kind, 0) + n
        counts[str(path.relative_to(ROOT))] = n
    return counts


def env_names() -> list[Report]:
    path = ROOT / ".env.example"
    out: list[Report] = []
    comment: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        if line.startswith("#"):
            comment.append(line.lstrip("# ").strip())
        elif "=" in line:
            name = line.split("=", 1)[0].strip()
            out.append(
                {
                    "name": name,
                    "note": " ".join(comment),
                    "secret": "PASSWORD" in name or "KEY" in name,
                }
            )
            comment = []
        else:
            comment = []
    return out


def missing_paths(data: object) -> list[str]:
    missing: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "file" and isinstance(value, str) and not (ROOT / value).exists():
                    missing.append(value)
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)
    return sorted(set(missing))


def main() -> None:
    parser = argparse.ArgumentParser(description="Writes docs/explainer/assets/data.js.")
    parser.add_argument("--check", action="store_true", help="only check that every source exists")
    args = parser.parse_args()
    data = build()
    missing = missing_paths(data)
    if missing:
        print("missing sources:", *missing, sep="\n  ")
        sys.exit(1)
    if args.check:
        print("every source exists")
        return
    body = json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        f"// Generated by scripts/docs/explainer_data.py. Do not edit.\nwindow.RELDOC = {body};\n",
        encoding="utf-8",
    )
    print(f"wrote {rel(OUT)} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
