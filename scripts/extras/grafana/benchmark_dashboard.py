# ruff: noqa: E501, PLR0913, PLR0917, PLR2004, RUF001, T201 - a description of panels: long PromQL, many options, en dashes in titles, and it prints where it wrote
"""Writes docker/extras/grafana/dashboards/benchmark.json, the "Benchmark live" dashboard.

The dashboard is generated, not edited by hand: each panel is one call below, so the layout and
the queries stay readable and every panel follows the same colours.
Run: python3 scripts/extras/grafana/benchmark_dashboard.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

OUT = Path("docker/extras/grafana/dashboards/benchmark.json")
DS = {"type": "prometheus", "uid": "prometheus"}
BLUE, LIGHT_BLUE, GREEN, LIGHT_GREEN = "#1f77b4", "#9ecae1", "#2ca02c", "#a1d99b"
SERIES = {
    "MySQL": BLUE,
    "MongoDB": GREEN,
    "MySQL before": LIGHT_BLUE,
    "MySQL after": BLUE,
    "MongoDB before": LIGHT_GREEN,
    "MongoDB after": GREEN,
    "MySQL read": BLUE,
    "MySQL returned": LIGHT_BLUE,
    "MongoDB read": GREEN,
    "MongoDB returned": LIGHT_GREEN,
    "before": "#9e9e9e",
    "after": "#ff7f0e",
    "this run": "#ff7f0e",
    "last finished": "#9e9e9e",
}
RENAME = {
    "mysql": "MySQL",
    "mongo": "MongoDB",
    "mysql baseline": "MySQL before",
    "mysql optimized": "MySQL after",
    "mongo baseline": "MongoDB before",
    "mongo optimized": "MongoDB after",
    "mysql read": "MySQL read",
    "mysql returned": "MySQL returned",
    "mongo read": "MongoDB read",
    "mongo returned": "MongoDB returned",
    "baseline": "before",
    "optimized": "after",
}
TARGET_COLOURS = [
    {
        "matcher": {"id": "byRegexp", "options": ".*mysql.*"},
        "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": BLUE}}],
    },
    {
        "matcher": {"id": "byRegexp", "options": ".*mongo.*"},
        "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": GREEN}}],
    },
]


class Layout:
    def __init__(self) -> None:
        self.panels: list[dict[str, Any]] = []
        self.y = 0
        self.x = 0
        self.row_height = 0

    def row(self, title: str) -> None:
        self._newline()
        self.panels.append(
            {
                "id": len(self.panels) + 1,
                "type": "row",
                "title": title,
                "collapsed": False,
                "gridPos": {"x": 0, "y": self.y, "w": 24, "h": 1},
                "panels": [],
            }
        )
        self.y += 1

    def add(self, panel: dict[str, Any], w: int, h: int) -> None:
        if self.x + w > 24:
            self._newline()
        panel["id"] = len(self.panels) + 1
        panel["gridPos"] = {"x": self.x, "y": self.y, "w": w, "h": h}
        panel["datasource"] = DS
        for target in panel.get("targets", []):
            target["datasource"] = DS
        self.panels.append(panel)
        self.x += w
        self.row_height = max(self.row_height, h)

    def _newline(self) -> None:
        self.y += self.row_height
        self.x = 0
        self.row_height = 0


def query(
    expr: str, legend: str = "", ref: str = "A", *, table: bool = False, instant: bool = False
) -> dict[str, Any]:
    q: dict[str, Any] = {"expr": expr, "legendFormat": legend, "refId": ref}
    if table:
        q.update({"format": "table", "instant": True, "range": False})
    elif instant:
        q.update({"instant": True, "range": False})
    return q


def colour_overrides(names: list[str]) -> list[dict[str, Any]]:
    return [
        {
            "matcher": {"id": "byName", "options": n},
            "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": SERIES[n]}}],
        }
        for n in names
    ]


def stat(
    title: str,
    desc: str,
    expr: str,
    legend: str,
    *,
    unit: str = "none",
    text: str = "value",
    mappings: list[Any] | None = None,
    thresholds: list[Any] | None = None,
    no_value: str = "-",
    sizes: tuple[int, int] | None = None,
) -> dict[str, Any]:
    return {
        "type": "stat",
        "title": title,
        "description": desc,
        "targets": [query(expr, legend, instant=True)],
        "fieldConfig": {
            "defaults": {
                "unit": unit,
                "noValue": no_value,
                "mappings": mappings or [],
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": thresholds or [{"color": "text", "value": None}],
                },
            },
            "overrides": [],
        },
        "options": {
            "text": {"titleSize": sizes[0], "valueSize": sizes[1]} if sizes else {},
            "textMode": text,
            "colorMode": "background" if mappings or thresholds else "none",
            "graphMode": "none",
            "justifyMode": "center",
            "wideLayout": True,
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
        },
    }


def verdict(ok: str, bad: str) -> list[Any]:
    return [
        {
            "type": "value",
            "options": {
                "1": {"text": ok, "color": "green", "index": 0},
                "0": {"text": bad, "color": "red", "index": 1},
            },
        }
    ]


def grouped_bars(
    title: str,
    desc: str,
    expr: str,
    row_field: str,
    column_field: str,
    names: list[str],
    *,
    unit: str = "ms",
    log: bool = False,
    decimals: int = 2,
) -> dict[str, Any]:
    custom: dict[str, Any] = {"fillOpacity": 85, "lineWidth": 0}
    if log:
        custom["scaleDistribution"] = {"type": "log", "log": 10}
    return {
        "type": "barchart",
        "title": title,
        "description": desc,
        # Natural order (R1, R2, ..., R10), done by Prometheus: Grafana's sortBy sorts as text.
        "targets": [query(f'sort_by_label({expr}, "{row_field}")', table=True)],
        "transformations": [
            {
                "id": "groupingToMatrix",
                "options": {
                    "columnField": column_field,
                    "rowField": row_field,
                    "valueField": "Value",
                },
            },
            {
                "id": "organize",
                "options": {"renameByName": {f"{row_field}\\{column_field}": row_field, **RENAME}},
            },
        ],
        "fieldConfig": {
            "defaults": {"unit": unit, "decimals": decimals, "custom": custom},
            "overrides": colour_overrides(names),
        },
        "options": {
            "orientation": "horizontal",
            "xField": row_field,
            "showValue": "always",
            "groupWidth": 0.8,
            "barWidth": 0.9,
            "legend": {"displayMode": "list", "placement": "bottom", "showLegend": True},
            "tooltip": {"mode": "multi"},
        },
    }


def series(
    title: str,
    desc: str,
    exprs: list[tuple[str, str]],
    *,
    unit: str = "ms",
    overrides: list[Any] | None = None,
) -> dict[str, Any]:
    return {
        "type": "timeseries",
        "title": title,
        "description": desc,
        "targets": [query(e, legend, chr(65 + i)) for i, (e, legend) in enumerate(exprs)],
        "fieldConfig": {
            "defaults": {
                "unit": unit,
                "min": 0,
                "custom": {
                    "lineWidth": 2,
                    "fillOpacity": 10,
                    "showPoints": "always",
                    "pointSize": 4,
                    "spanNulls": True,
                },
            },
            "overrides": TARGET_COLOURS if overrides is None else overrides,
        },
        "options": {
            "legend": {"displayMode": "list", "placement": "bottom", "showLegend": True},
            "tooltip": {"mode": "multi", "sort": "desc"},
        },
    }


def build() -> dict[str, Any]:
    d = Layout()

    d.row("The level")
    d.add(
        stat(
            "Step now",
            "The step the level is on; FAILED and its name if one failed.",
            "topk(1, reldoc_level_step)",
            "{{step}}",
            text="name",
        ),
        6,
        4,
    )
    d.add(
        {
            "type": "gauge",
            "title": "Steps done",
            "description": "Steps done of the level's steps.",
            "targets": [query("reldoc_level_steps_done / reldoc_level_steps_total", instant=True)],
            "fieldConfig": {
                "defaults": {
                    "unit": "percentunit",
                    "min": 0,
                    "max": 1,
                    "noValue": "-",
                    "color": {"mode": "fixed", "fixedColor": "#ff7f0e"},
                },
                "overrides": [],
            },
            "options": {
                "showThresholdMarkers": False,
                "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            },
        },
        4,
        4,
    )
    d.add(
        stat(
            "Running for",
            "Since the level started.",
            "time() - reldoc_level_started_seconds",
            "",
            unit="s",
        ),
        4,
        4,
    )
    d.add(
        stat(
            "Left, estimated",
            "From the last finished run of the same level; steps it never ran are not counted.",
            "reldoc_level_left_seconds",
            "",
            unit="s",
            no_value="no earlier run",
        ),
        4,
        4,
    )
    d.add(
        stat(
            "Session",
            "Where the level writes its reports.",
            "topk(1, reldoc_level_step)",
            "{{session}}",
            text="name",
        ),
        6,
        4,
    )
    d.add(
        grouped_bars(
            "Each step: this run and the last finished one (s)",
            "How long each step took, next to the last finished run of the same level.",
            'label_replace(reldoc_level_step_seconds, "run", "this run", "", "")'
            ' or label_replace(reldoc_level_step_expected_seconds, "run", "last finished", "", "")',
            "step",
            "run",
            ["this run", "last finished"],
            unit="s",
            decimals=0,
        ),
        24,
        8,
    )

    d.row("Same data, same answers")
    for state, label in (("baseline", "before optimize"), ("optimized", "after optimize")):
        d.add(
            stat(
                f"Answers, {label}",
                "R1–R9: the same result in both databases (make answers).",
                f'reldoc_answer_same{{state="{state}"}}',
                "{{kind}}",
                text="value_and_name",
                mappings=verdict("same", "DIFFERENT"),
                no_value="not run yet",
                sizes=(14, 16),
            ),
            9,
            4,
        )
    d.add(
        stat(
            "Failed calls",
            "Calls that raised an error; must stay 0.",
            "sum(reldoc_operation_errors_total)",
            "",
            thresholds=[{"color": "green", "value": None}, {"color": "red", "value": 1}],
        ),
        3,
        4,
    )
    d.add(
        stat(
            "Retried transactions",
            "Conflicts retried by the clients (concurrency).",
            "sum(reldoc_retried_transactions_total)",
            "",
            thresholds=[{"color": "green", "value": None}, {"color": "orange", "value": 1}],
        ),
        3,
        4,
    )
    d.add(
        stat(
            "Verify: the same data in both databases",
            "Each of the checks of make verify.",
            "reldoc_verify_passed",
            "{{check}}",
            text="value_and_name",
            mappings=verdict("OK", "FAILED"),
            no_value="not run yet",
            sizes=(12, 20),
        ),
        24,
        7,
    )

    d.row("Load (make rebuild)")
    d.add(
        grouped_bars(
            "Rows loaded per table (%)",
            "How far each table is, in each database.",
            "100 * sum by (target, table) (reldoc_load_rows_written_total)"
            " / sum by (target, table) (reldoc_load_rows_planned)",
            "table",
            "target",
            ["MySQL", "MongoDB"],
            unit="percent",
            decimals=0,
        ),
        12,
        9,
    )
    d.add(
        series(
            "Rows written per second",
            "Load speed of each database.",
            [("sum by (target) (rate(reldoc_load_rows_written_total[10s]))", "{{target}}")],
            unit="rowsps",
        ),
        12,
        9,
    )

    d.row("Each query and write, one call at a time (make time)")
    d.add(
        grouped_bars(
            "Reads R1–R10: latest call, before and after optimize (ms)",
            "Each read in both databases, before and after the indexes and improvements. Shorter is faster.",
            'label_join(reldoc_last_call_seconds{kind=~"R[0-9]+"} * 1000, "series", " ", "target", "state")',
            "kind",
            "series",
            ["MySQL before", "MySQL after", "MongoDB before", "MongoDB after"],
        ),
        12,
        16,
    )
    d.add(
        {
            "type": "bargauge",
            "title": "MongoDB time ÷ MySQL time",
            "description": "Above 1 (blue): MySQL is faster by that factor. Below 1 (green):"
            " MongoDB is faster. before = baseline, after = optimized.",
            "targets": [
                query(
                    'sort_desc(label_replace(label_replace(reldoc_last_call_seconds{target="mongo"}'
                    ' / ignoring(target) reldoc_last_call_seconds{target="mysql"},'
                    ' "state", "before", "state", "baseline"), "state", "after", "state", "optimized"))',
                    "{{kind}} {{state}}",
                    instant=True,
                )
            ],
            "fieldConfig": {
                "defaults": {
                    "unit": "x",
                    "decimals": 1,
                    "min": 0,
                    "color": {"mode": "thresholds"},
                    "thresholds": {
                        "mode": "absolute",
                        "steps": [{"color": GREEN, "value": None}, {"color": BLUE, "value": 1}],
                    },
                },
                "overrides": [],
            },
            "options": {
                "orientation": "horizontal",
                "displayMode": "basic",
                "showUnfilled": True,
                "valueMode": "color",
                "namePlacement": "left",
                "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            },
        },
        12,
        16,
    )
    d.add(
        stat(
            "Time: run",
            "The run the timing is on, of all its runs; warmup runs are not counted.",
            "reldoc_progress_done",
            "{{state}}",
            text="value_and_name",
        ),
        6,
        4,
    )
    d.add(
        {
            "type": "gauge",
            "title": "Time: done",
            "description": "Runs done of all runs.",
            "targets": [
                query("reldoc_progress_done / reldoc_progress_total", "{{state}}", instant=True)
            ],
            "fieldConfig": {
                "defaults": {
                    "unit": "percentunit",
                    "min": 0,
                    "max": 1,
                    "noValue": "-",
                    "color": {"mode": "fixed", "fixedColor": "#ff7f0e"},
                },
                "overrides": [],
            },
            "options": {
                "showThresholdMarkers": False,
                "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            },
        },
        6,
        4,
    )
    d.add(
        series(
            "Inserts: W1 rate a movie (ms)",
            "The rating, the movie and user totals, in one transaction.",
            [('reldoc_last_call_seconds{kind="W1"} * 1000', "{{target}} {{state}}")],
        ),
        12,
        7,
    )
    d.add(
        series(
            "Updates: W2 change a rating (ms)",
            "The new rating and the totals' difference.",
            [('reldoc_last_call_seconds{kind="W2"} * 1000', "{{target}} {{state}}")],
        ),
        12,
        7,
    )
    d.add(
        series(
            "Deletes: W3 rating, W4 user (ms)",
            "W3 removes a rating and its totals; W4 the reserved user.",
            [('reldoc_last_call_seconds{kind=~"W3|W4"} * 1000', "{{kind}} {{target}} {{state}}")],
        ),
        12,
        7,
    )
    for state, label in (("baseline", "before optimize"), ("optimized", "after optimize")):
        d.add(
            grouped_bars(
                f"Rows read vs returned, {label}",
                "Rows (MySQL) or documents (MongoDB) the engine read for the latest call, against what it"
                " returned. Far apart means a scan. Log scale.",
                f'label_join(label_replace(reldoc_rows_read{{state="{state}"}}, "what", "read", "", "")'
                f' or label_replace(reldoc_rows_returned{{state="{state}"}}, "what", "returned", "", ""),'
                ' "series", " ", "target", "what")',
                "kind",
                "series",
                ["MySQL read", "MySQL returned", "MongoDB read", "MongoDB returned"],
                unit="short",
                log=True,
                decimals=0,
            ),
            12,
            14,
        )

    d.row("Indexes in place")
    d.add(
        stat(
            "Index groups",
            "Each group of the catalog, in place or not, in each database.",
            "reldoc_index_group_in_place",
            "{{target}} · group {{group}}",
            text="value_and_name",
            mappings=[
                {
                    "type": "value",
                    "options": {
                        "1": {"text": "in place", "color": "green", "index": 0},
                        "0": {"text": "absent", "color": "#555555", "index": 1},
                    },
                }
            ],
            no_value="not read yet",
            sizes=(13, 18),
        ),
        18,
        10,
    )
    d.add(
        stat(
            "Index size",
            "All indexes of each database, the schema's included.",
            "reldoc_index_bytes",
            "{{target}}",
            unit="bytes",
            text="value_and_name",
        ),
        6,
        10,
    )

    d.row("Concurrent clients (make bench-concurrency)")
    d.add(
        {
            "type": "state-timeline",
            "title": "What is running",
            "description": "Which database is measured, with how many clients; 'time' is one call at a time.",
            "targets": [query("reldoc_run_clients", "{{target}} {{choice}} {{state}}")],
            "fieldConfig": {
                "defaults": {
                    "unit": "short",
                    "custom": {"lineWidth": 0, "fillOpacity": 80},
                    "color": {"mode": "continuous-BlYlRd"},
                    "min": 0,
                    "max": 32,
                    "mappings": [
                        {
                            "type": "value",
                            "options": {"0": {"text": "idle", "color": "transparent", "index": 0}},
                        }
                    ],
                },
                "overrides": [],
            },
            "options": {
                "mergeValues": True,
                "showValue": "auto",
                "alignValue": "center",
                "rowHeight": 0.8,
                "legend": {"showLegend": False},
                "tooltip": {"mode": "single"},
            },
        },
        24,
        5,
    )
    d.add(
        series(
            "MySQL: statements per second",
            "Counted by the database, so clients in processes show too.",
            [
                (
                    'sum by (command) (rate(mysql_global_status_commands_total{command=~"select|insert|update|delete"}[1m]))',
                    "{{command}}",
                )
            ],
            unit="ops",
            overrides=[],
        ),
        12,
        8,
    )
    d.add(
        series(
            "MongoDB: operations per second",
            "Counted by the database, so clients in processes show too.",
            [
                (
                    'sum by (legacy_op_type) (rate(mongodb_ss_opcounters{legacy_op_type=~"query|insert|update|delete"}[1m]))',
                    "{{legacy_op_type}}",
                )
            ],
            unit="ops",
            overrides=[],
        ),
        12,
        8,
    )
    d.add(
        series(
            "Database CPU (cores)",
            "The CPU each database container uses.",
            [
                (
                    'sum by (container_label_com_docker_compose_service) (rate(container_cpu_usage_seconds_total{container_label_com_docker_compose_service=~"mysql|mongo"}[1m]))',
                    "{{container_label_com_docker_compose_service}}",
                )
            ],
            unit="short",
        ),
        12,
        8,
    )
    d.add(
        series(
            "Client operations per second (--metrics)",
            "What the clients finished; needs bench-concurrency --metrics.",
            [("sum by (target) (rate(reldoc_operations_total[30s]))", "{{target}}")],
            unit="ops",
        ),
        12,
        8,
    )

    return {
        "uid": "reldoc-benchmark",
        "title": "Benchmark live",
        "description": "A level as it runs (MONITORING=1): its steps, the same data and answers, the load, each query and write before and after, the indexes and concurrent clients. Not official results.",
        "tags": ["reldoc"],
        "schemaVersion": 39,
        "version": 3,
        "refresh": "5s",
        "time": {"from": "now-15m", "to": "now"},
        "panels": d.panels,
    }


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
