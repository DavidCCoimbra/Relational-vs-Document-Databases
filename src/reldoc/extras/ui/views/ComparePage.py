from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import streamlit as st

from reldoc.extras.ui.charts.ResultCharts import ResultCharts
from reldoc.extras.ui.sessions.CodeArchive import CodeArchive
from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class ComparePage(PageBase):
    title: ClassVar[str] = "Compare sessions"
    icon: ClassVar[str] = ":material/compare_arrows:"

    @override
    def render(self, session: SessionDto) -> None:
        names = [s.name for s in self._catalog.sessions()]
        others = [name for name in names if name != session.name]
        if not others:
            st.info("Only one session on disk: run a level again to compare.")
            return
        st.markdown(f"**A**: `{session.name}` (the one chosen in the sidebar)")
        other = st.selectbox("**B**", others)
        other_version = next(s.code_version for s in self._catalog.sessions() if s.name == other)
        a = self._reports(session.name).times()
        b = self._reports(other).times()
        if a.empty or b.empty:
            st.info("Both sessions need a timing to compare.")
            return
        joined = a.merge(b, on=["operation", "target", "state"], suffixes=(" A", " B"))
        joined["change %"] = 100 * (joined["p50_ms B"] - joined["p50_ms A"]) / joined["p50_ms A"]
        joined["series"] = [
            ResultCharts.series_name(t, s)
            for t, s in zip(joined["target"], joined["state"], strict=True)
        ]
        st.altair_chart(
            ResultCharts.grouped_bars(
                joined,
                category="operation",
                value="change %",
                series="series",
                title="Median of B against A (%): above 0, B is slower",
            ),
            width="stretch",
        )
        st.dataframe(
            joined[["operation", "series", "p50_ms A", "p50_ms B", "change %"]].round(2),
            hide_index=True,
            width="stretch",
        )
        st.caption("On a laptop, differences under about 10% are run-to-run noise.")
        self._code(session.code_version, other_version)

    def _code(self, old: str, new: str) -> None:
        st.subheader("What changed in the code")
        if old == new:
            st.info(f"Both sessions ran the same code ({old}).")
            return
        archive = CodeArchive(self._manifests_dir.parent / "code")
        changes = archive.changes(old, new)
        if not any(changes.values()):
            st.info("The code archives of these versions are not in data/code.")
            return
        st.dataframe(
            {kind: ", ".join(names) or "-" for kind, names in changes.items()},
            width="stretch",
        )
        if changes["changed"]:
            name = st.selectbox("Diff of", changes["changed"])
            st.container(height=420).code(
                archive.diff(old, new, name) or "(no text difference)", language="diff"
            )
