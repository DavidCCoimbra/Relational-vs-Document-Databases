from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd
import streamlit as st

from reldoc.benchmark.timing.OperationOrder import OperationOrder
from reldoc.extras.ui.charts.ResultCharts import ResultCharts
from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class HistoryPage(PageBase):
    title: ClassVar[str] = "History"
    icon: ClassVar[str] = ":material/timeline:"

    @override
    def render(self, session: SessionDto) -> None:
        st.caption("One query across every session of the same level: a stable number, or noise.")
        official = st.toggle("Official runs only (no monitoring)", value=True)
        frames = []
        for other in self._catalog.sessions():
            if other.level != session.level or (official and other.monitoring):
                continue
            times = self._reports(other.name).times()
            if times.empty:
                continue
            times["session"] = other.started.strftime("%m-%d %H:%M")
            times["code"] = other.code_version
            frames.append(times)
        if not frames:
            st.info("No timings in the sessions of this level yet.")
            return
        history = pd.concat(frames).sort_values("session")
        operation = st.selectbox("Query", OperationOrder.sort(list(history["operation"])))
        chosen = history[history["operation"] == operation].copy()
        chosen["series"] = [
            ResultCharts.series_name(t, s)
            for t, s in zip(chosen["target"], chosen["state"], strict=True)
        ]
        st.altair_chart(
            ResultCharts.lines(
                chosen,
                x="session",
                value="p50_ms",
                series="series",
                title=f"{operation}: median (ms) per session",
            ),
            width="stretch",
        )
        st.dataframe(
            chosen.pivot_table(index=["session", "code"], columns="series", values="p50_ms").round(
                2
            ),
            width="stretch",
        )
