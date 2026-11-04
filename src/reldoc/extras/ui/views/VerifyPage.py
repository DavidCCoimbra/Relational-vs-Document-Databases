from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import streamlit as st

from reldoc.extras.ui.charts.ResultCharts import ResultCharts
from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class VerifyPage(PageBase):
    title: ClassVar[str] = "Data and load"
    icon: ClassVar[str] = ":material/database:"

    @override
    def render(self, session: SessionDto) -> None:
        reports = self._reports(session.name)
        verify = reports.verify()
        st.subheader("Verify: the same data in both databases")
        if verify.empty:
            st.info("No verify in this session yet.")
        else:
            st.dataframe(verify, hide_index=True, use_container_width=True)
        loads = reports.loads()
        st.subheader("Load")
        if loads.empty:
            st.info("No load in this session yet.")
            return
        loads["database"] = [ResultCharts.series_name(t) for t in loads["target"]]
        st.dataframe(loads.groupby("database")["seconds"].median().rename("median seconds"))
        counts = reports.counts()
        if not counts.empty:
            counts["database"] = [ResultCharts.series_name(t) for t in counts["target"]]
            st.dataframe(
                counts.pivot_table(index="table", columns="database", values="rows"),
                use_container_width=True,
            )
