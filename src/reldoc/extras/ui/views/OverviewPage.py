from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd
import streamlit as st

from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class OverviewPage(PageBase):
    title: ClassVar[str] = "Overview"
    icon: ClassVar[str] = ":material/dashboard:"

    @override
    def render(self, session: SessionDto) -> None:
        reports = self._reports(session.name)
        steps = self._catalog.steps(session)
        verify = reports.verify()
        answers = reports.answers()
        same = [a["same"] for state in answers.values() for a in state]
        cards = st.columns(4)
        cards[0].metric("Level", session.level, "monitored" if session.monitoring else "official")
        cards[1].metric(
            "Steps done",
            sum(s.status != "running" for s in steps),
            "finished" if session.finished else "unfinished",
        )
        cards[2].metric(
            "Verify", f"{int(verify['passed'].sum())} of {len(verify)}" if not verify.empty else "-"
        )
        cards[3].metric("Same answers", f"{sum(same)} of {len(same)}" if same else "-")
        if session.monitoring:
            st.warning("Measured with monitoring on: not an official result.")
        st.download_button(
            "Download this session (reports, steps, logs) as ZIP",
            reports.archive(),
            file_name=f"{session.name}.zip",
            mime="application/zip",
        )
        machine = reports.machine()
        if machine:
            with st.expander("Where it ran: the machine and each engine's settings"):
                st.dataframe(
                    pd.DataFrame(
                        {"setting": list(machine), "value": [str(v) for v in machine.values()]}
                    ),
                    hide_index=True,
                    width="stretch",
                )
        st.subheader("Every session")
        table = pd.DataFrame(
            [
                {
                    "session": s.name,
                    "started (UTC)": s.started.strftime("%Y-%m-%d %H:%M"),
                    "level": s.level,
                    "monitoring": s.monitoring,
                    "code": s.code_version,
                    "finished": s.finished,
                }
                for s in self._catalog.sessions()
            ]
        )
        st.dataframe(table, hide_index=True, width="stretch")
