from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

import streamlit as st

from reldoc.extras.ui.sessions.SessionCatalog import SessionCatalog
from reldoc.extras.ui.views.AnswersPage import AnswersPage
from reldoc.extras.ui.views.ComparePage import ComparePage
from reldoc.extras.ui.views.DocsPage import DocsPage
from reldoc.extras.ui.views.HistoryPage import HistoryPage
from reldoc.extras.ui.views.MeasurementsPage import MeasurementsPage
from reldoc.extras.ui.views.OverviewPage import OverviewPage
from reldoc.extras.ui.views.PlaygroundPage import PlaygroundPage
from reldoc.extras.ui.views.RecordsPage import RecordsPage
from reldoc.extras.ui.views.StepsPage import StepsPage
from reldoc.extras.ui.views.TimesPage import TimesPage
from reldoc.extras.ui.views.UmlPage import UmlPage
from reldoc.extras.ui.views.VerifyPage import VerifyPage
from reldoc.extras.ui.views.WalkthroughPage import WalkthroughPage
from reldoc.framework.core.config.AppSettings import AppSettings

if TYPE_CHECKING:
    from streamlit.navigation.page import StreamlitPage

    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto
    from reldoc.extras.ui.views.abstracts.PageBase import PageBase


class ResultsApp:
    PAGES: ClassVar[tuple[type[PageBase], ...]] = (
        OverviewPage,
        WalkthroughPage,
        TimesPage,
        AnswersPage,
        VerifyPage,
        StepsPage,
        ComparePage,
        HistoryPage,
        MeasurementsPage,
        PlaygroundPage,
        RecordsPage,
        DocsPage,
        UmlPage,
    )

    def __init__(self) -> None:
        self._manifests_dir = AppSettings().manifests_dir
        self._catalog = SessionCatalog(self._manifests_dir)

    def render(self) -> None:
        st.set_page_config(
            page_title="reldoc results", page_icon=":material/insights:", layout="wide"
        )
        sessions = self._catalog.sessions()
        st.sidebar.title("reldoc results")
        if not sessions:
            st.info("No sessions yet: run a level first (`make level-1`).")
            return
        session = st.sidebar.selectbox(
            "Session",
            sessions,
            format_func=self._label,
        )
        st.sidebar.caption(f"`{session.name}`")
        pages = [page(self._catalog, self._manifests_dir) for page in self.PAGES]
        navigation = st.navigation([self._page(page, session) for page in pages])
        st.title(navigation.title)
        navigation.run()

    @staticmethod
    def _label(session: SessionDto) -> str:
        watched = " · monitored" if session.monitoring else ""
        unfinished = "" if session.finished else " · unfinished"
        return f"level {session.level} · {session.started:%Y-%m-%d %H:%M}{watched}{unfinished}"

    @staticmethod
    def _page(page: PageBase, session: SessionDto) -> StreamlitPage:
        def show() -> None:
            page.render(session)

        slug = type(page).__name__.removesuffix("Page").lower()
        return st.Page(show, title=page.title, icon=page.icon, url_path=slug)


if __name__ == "__main__":
    ResultsApp().render()
