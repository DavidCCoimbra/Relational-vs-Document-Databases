from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd
import streamlit as st

from reldoc.benchmark.summary.MarkdownTable import MarkdownTable
from reldoc.benchmark.timing.OperationOrder import OperationOrder
from reldoc.extras.ui.charts.ResultCharts import ResultCharts
from reldoc.extras.ui.playground.QuerySource import QuerySource
from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class TimesPage(PageBase):
    title: ClassVar[str] = "Query times"
    icon: ClassVar[str] = ":material/timer:"
    NOISY: ClassVar[float] = 1.5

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
            width="stretch",
        )
        writes.altair_chart(
            ResultCharts.grouped_bars(
                times[times["operation"].str.startswith("W")],
                category="operation",
                value=statistic,
                series="series",
                title="Writes (ms)",
            ),
            width="stretch",
        )
        st.subheader("Before and after, side by side")
        st.dataframe(self._table(times, statistic), hide_index=True, width="stretch")
        st.subheader("Stability")
        st.caption(
            f"p95 against the median: above {self.NOISY:.1f}x, a few slow calls pull the tail;"
            " read that operation's numbers with care."
        )
        stability = times.assign(spread=(times["p95_ms"] / times["p50_ms"]).round(2))
        stability["noisy"] = stability["spread"] > self.NOISY
        st.dataframe(
            stability[["operation", "series", "p50_ms", "p95_ms", "spread", "noisy", "runs"]],
            hide_index=True,
            width="stretch",
        )
        st.download_button(
            "Download these times as CSV",
            times.drop(columns="series").to_csv(index=False),
            file_name=f"{session.name}-times.csv",
            mime="text/csv",
        )
        st.subheader("The code behind each operation")
        operation = st.selectbox("Operation", list(QuerySource.METHODS))
        mysql_code, mongo_code = QuerySource.of(operation)
        left, right = st.columns(2)
        left.markdown("**MySQL**")
        left.container(height=420).code(mysql_code, language="python")
        right.markdown("**MongoDB**")
        right.container(height=420).code(mongo_code, language="python")
        st.caption(
            "To see the exact SQL and MongoDB command, and each plan, run it in the Playground."
        )
        work = reports.work()
        if not work.empty:
            st.subheader("Rows read against rows returned (median per call)")
            st.caption("Far apart means the engine read much more than it returned: a scan.")
            st.dataframe(work, hide_index=True, width="stretch")

    @staticmethod
    def _table(times: pd.DataFrame, statistic: str) -> pd.DataFrame:
        wide = times.pivot_table(index="operation", columns="series", values=statistic)
        wide = wide.loc[OperationOrder.sort(list(wide.index))]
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
