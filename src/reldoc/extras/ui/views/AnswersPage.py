from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, override

import pandas as pd
import streamlit as st

from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class AnswersPage(PageBase):
    title: ClassVar[str] = "Answers"
    icon: ClassVar[str] = ":material/fact_check:"

    @override
    def render(self, session: SessionDto) -> None:
        reports = self._reports(session.name)
        answers = reports.answers()
        if not answers:
            st.info("No answers in this session yet: its level runs `make answers`.")
            return
        st.caption(f"Inputs: {reports.inputs()}")
        state = st.radio("State", list(answers), horizontal=True)
        chosen = answers[state]
        verdicts = {a["operation"]: ["same" if a["same"] else "DIFFERENT"] for a in chosen}
        st.dataframe(pd.DataFrame(verdicts), hide_index=True, width="stretch")
        for answer in chosen:
            mark = "same" if answer["same"] else "DIFFERENT"
            with st.expander(f"{answer['operation']}: {mark}", expanded=not answer["same"]):
                mysql, mongo = st.columns(2)
                mysql.markdown("**MySQL**")
                self._value(mysql, answer["mysql"])
                mongo.markdown("**MongoDB**")
                self._value(mongo, answer["mongo"])

    @staticmethod
    def _value(column: Any, value: Any) -> None:  # noqa: ANN401 - a column and a plain result
        if isinstance(value, list) and value and all(isinstance(row, dict) for row in value):
            column.dataframe(pd.json_normalize(value), hide_index=True, width="stretch")
        else:
            column.container(height=360).json(value, expanded=2)
