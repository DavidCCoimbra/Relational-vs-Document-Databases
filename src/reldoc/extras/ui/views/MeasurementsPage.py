from __future__ import annotations

import json
from typing import TYPE_CHECKING, ClassVar, override

import streamlit as st

from reldoc.extras.ui.charts.ResultCharts import ResultCharts
from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class MeasurementsPage(PageBase):
    title: ClassVar[str] = "Storage, concurrency, plans"
    icon: ClassVar[str] = ":material/stacked_bar_chart:"

    @override
    def render(self, session: SessionDto) -> None:
        reports = self._reports(session.name)
        storage, concurrency, plans = reports.storage(), reports.concurrency(), reports.plans()
        if storage.empty and concurrency.empty and not plans:
            st.info("Level 2 measures storage, concurrency and plans; this session has none.")
            return
        if not storage.empty:
            st.subheader("Storage (MB)")
            storage["series"] = [
                ResultCharts.series_name(t, s)
                for t, s in zip(storage["target"], storage["state"], strict=True)
            ]
            st.dataframe(
                storage[["series", "data_mb", "indexes_mb"]],
                hide_index=True,
                use_container_width=True,
            )
        if not concurrency.empty:
            st.subheader("Concurrent clients")
            movies = st.radio("Movies chosen", sorted(set(concurrency["movies"])), horizontal=True)
            chosen = concurrency[concurrency["movies"] == movies].copy()
            chosen["series"] = [
                ResultCharts.series_name(t, s)
                for t, s in zip(chosen["target"], chosen["state"], strict=True)
            ]
            st.altair_chart(
                ResultCharts.lines(
                    chosen,
                    x="clients",
                    value="ops_per_s",
                    series="series",
                    title="Operations per second",
                ),
                use_container_width=True,
            )
        for state, report in plans.items():
            st.subheader(f"Execution plans, {state}")
            for target in ("mysql", "mongo"):
                with st.expander(ResultCharts.series_name(target)):
                    for operation, plan in (report.get(target) or {}).items():
                        st.markdown(f"**{operation}**")
                        text = (
                            "\n".join(plan)
                            if isinstance(plan, list)
                            else json.dumps(plan, indent=2)
                        )
                        st.code(text, language="text")
