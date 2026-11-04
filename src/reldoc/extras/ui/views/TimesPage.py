from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd
import streamlit as st

from reldoc.benchmark.summary.MarkdownTable import MarkdownTable
from reldoc.extras.ui.charts.ResultCharts import ResultCharts
from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class TimesPage(PageBase):
    title: ClassVar[str] = "Query times"
    icon: ClassVar[str] = ":material/timer:"

    @override
    def render(self, session: SessionDto) -> None:
        reports = self._reports(session.name)
        times = reports.times()
        if times.empty:
            st.info("No timing in this session yet: its level runs `make time`.")
            return
        statistic = st.radio(
            "Statistic",
            ["p50_ms", "p95_ms"],
            horizontal=True,
            format_func=lambda s: "median" if s == "p50_ms" else "95th percentile",
        )
        times["series"] = [
            ResultCharts.series_name(t, s)
            for t, s in zip(times["target"], times["state"], strict=True)
        ]
        reads, writes = st.columns(2)
        reads.altair_chart(
            ResultCharts.grouped_bars(
                times[times["operation"].str.startswith("R")],
                category="operation",
                value=statistic,
                series="series",
                title="Reads (ms)",
            ),
            use_container_width=True,
        )
        writes.altair_chart(
            ResultCharts.grouped_bars(
                times[times["operation"].str.startswith("W")],
                category="operation",
                value=statistic,
                series="series",
                title="Writes (ms)",
            ),
            use_container_width=True,
        )
        st.subheader("Before and after, side by side")
        st.dataframe(self._table(times, statistic), hide_index=True, use_container_width=True)
        work = reports.work()
        if not work.empty:
            st.subheader("Rows read against rows returned (median per call)")
            st.caption("Far apart means the engine read much more than it returned: a scan.")
            st.dataframe(work, hide_index=True, use_container_width=True)

    @staticmethod
    def _table(times: pd.DataFrame, statistic: str) -> pd.DataFrame:
        wide = times.pivot_table(index="operation", columns="series", values=statistic)
        rows = []
        for operation, values in wide.iterrows():
            row: dict[str, object] = {"operation": operation}
            for db in ("MySQL", "MongoDB"):
                before, after = values.get(f"{db} before"), values.get(f"{db} after")
                row[f"{db} before"] = before
                row[f"{db} after"] = after
                row[f"{db} change"] = MarkdownTable.factor(before, after)
            rows.append(row)
        return pd.DataFrame(rows)
