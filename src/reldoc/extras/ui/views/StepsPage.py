from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd
import streamlit as st

from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class StepsPage(PageBase):
    title: ClassVar[str] = "Steps and logs"
    icon: ClassVar[str] = ":material/list_alt:"

    @override
    def render(self, session: SessionDto) -> None:
        steps = self._catalog.steps(session)
        if not steps:
            st.info("This session has no steps yet.")
            return
        st.dataframe(
            pd.DataFrame([asdict(step) for step in steps]),
            hide_index=True,
            use_container_width=True,
        )
        chosen = st.selectbox("Log of", [step.name for step in steps])
        st.code(self._catalog.log(session, chosen) or "(empty)", language="text")
