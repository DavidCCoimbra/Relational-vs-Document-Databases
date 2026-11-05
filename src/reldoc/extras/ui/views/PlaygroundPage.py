from __future__ import annotations

from dataclasses import fields
from typing import TYPE_CHECKING, Any, ClassVar, override

import pandas as pd
import streamlit as st

from reldoc.bootstrap.Workbench import Workbench
from reldoc.extras.ui.charts.ResultCharts import ResultCharts
from reldoc.extras.ui.playground.dtos.PlaygroundInputsDto import PlaygroundInputsDto
from reldoc.extras.ui.playground.PlaygroundQueries import PlaygroundQueries
from reldoc.extras.ui.playground.QueryProbe import QueryProbe
from reldoc.extras.ui.views.abstracts.PageBase import PageBase
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.Settings import Settings

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class PlaygroundPage(PageBase):
    title: ClassVar[str] = "Playground"
    icon: ClassVar[str] = ":material/science:"
    LAST: ClassVar[str] = "playground_last"

    @override
    def render(self, session: SessionDto) -> None:
        st.caption(
            "Any read, with your inputs, run now in both databases: the answer, the time of this"
            " one call (not a measurement), what each database received and its plan."
            " Nothing is saved."
        )
        operation = st.selectbox(
            "Query",
            list(PlaygroundQueries.TITLES),
            format_func=PlaygroundQueries.TITLES.__getitem__,
        )
        optimized = st.toggle("Optimized (run `make optimize` first)", value=False)
        inputs = self._inputs(operation, self._defaults(session))
        asked = (operation, inputs, optimized)
        if st.button("Run in both databases", type="primary"):
            try:
                probe, workbench = self._probe()
                probed = probe.run(workbench, operation, inputs, optimized=optimized)
            except Exception as error:  # noqa: BLE001 - the page says why instead of failing
                name = type(error).__name__
                st.error(f"The databases do not answer ({name}): start them with `make up`.")
                return
            st.session_state[self.LAST] = (asked, probed)
        last = st.session_state.get(self.LAST)
        if last is None or last[0] != asked:
            return
        probed = last[1]
        mysql, mongo = probed[Target.MYSQL], probed[Target.MONGO]
        if mysql.error or mongo.error:
            st.error(f"MySQL: {mysql.error or 'ok'} · MongoDB: {mongo.error or 'ok'}")
        else:
            same = mysql.result == mongo.result
            (st.success if same else st.error)(
                "Same answer in both" if same else "The answers DIFFER"
            )
        columns = st.columns(2)
        for column, call in zip(columns, (mysql, mongo), strict=True):
            label = ResultCharts.series_name(call.target)
            column.markdown(f"### {label}")
            if call.elapsed_ms is not None:
                column.metric("This call", f"{call.elapsed_ms:.2f} ms")
            box = column.container(height=360)
            self._result(box, call.result)
            with column.expander("What it received"):
                for text in call.sent:
                    st.code(text, language="sql" if call.target == "mysql" else "json")
            with column.expander("Its plan"):
                for text in call.plans:
                    st.code(text, language="text" if call.target == "mysql" else "json")

    @staticmethod
    @st.cache_resource
    def _probe() -> tuple[QueryProbe, Workbench]:
        probe = QueryProbe()
        return probe, Workbench(Settings.load())

    def _defaults(self, session: SessionDto) -> PlaygroundInputsDto:
        planned = self._reports(session.name).inputs()
        center = planned.get("center", {})
        return PlaygroundInputsDto(
            user_id=int(planned.get("user_id", 1)),
            movie_id=int(planned.get("movie_id", 862)),
            person_id=int(planned.get("person_id", 31)),
            longitude=float(center.get("longitude", -9.14)),
            latitude=float(center.get("latitude", 38.72)),
        )

    @staticmethod
    def _inputs(operation: str, defaults: PlaygroundInputsDto) -> PlaygroundInputsDto:
        wanted = PlaygroundQueries.INPUTS[operation]
        values: dict[str, Any] = {}
        columns = st.columns(max(len(wanted), 1))
        for column, name in zip(columns, wanted, strict=False):
            default = getattr(defaults, name)
            if isinstance(default, str):
                values[name] = column.text_input(name, default)
            elif isinstance(default, float):
                values[name] = column.number_input(name, value=default, format="%.4f")
            else:
                values[name] = int(column.number_input(name, value=default, step=1))
        kept = {f.name: getattr(defaults, f.name) for f in fields(defaults)}
        return PlaygroundInputsDto(**{**kept, **values})

    @staticmethod
    def _result(box: Any, value: Any) -> None:  # noqa: ANN401 - a container and a plain result
        if isinstance(value, list) and value and all(isinstance(row, dict) for row in value):
            box.dataframe(pd.json_normalize(value), hide_index=True, width="stretch")
        else:
            box.json(value, expanded=2)
