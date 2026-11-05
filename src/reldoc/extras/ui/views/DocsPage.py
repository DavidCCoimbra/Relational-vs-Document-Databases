from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, override

import streamlit as st

from reldoc.extras.ui.library.DocLibrary import DocLibrary
from reldoc.extras.ui.library.MermaidView import MermaidView
from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class DocsPage(PageBase):
    title: ClassVar[str] = "Docs"
    icon: ClassVar[str] = ":material/menu_book:"
    START: ClassVar[str] = "docs/README.md"

    @override
    def render(self, session: SessionDto) -> None:
        library = DocLibrary(self._root())
        pages = library.pages()
        if not pages:
            st.info("No docs found: the app needs the project's docs/ folder.")
            return
        asked = st.query_params.get("doc", self.START)
        chosen = st.selectbox("Document", pages, index=pages.index(asked) if asked in pages else 0)
        if chosen != asked:
            st.query_params["doc"] = chosen
        for kind, body in library.blocks(chosen):
            if kind == "mermaid":
                MermaidView.show(body)
            else:
                st.markdown(body)

    def _root(self) -> Path:
        """The project root: two levels above data/manifests."""
        return Path(self._manifests_dir).resolve().parents[1]
