from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, override

import pandas as pd
import streamlit as st

from reldoc.extras.ui.library.MermaidView import MermaidView
from reldoc.extras.ui.library.UmlDiagram import UmlDiagram
from reldoc.extras.ui.library.UmlModel import UmlModel
from reldoc.extras.ui.views.abstracts.PageBase import PageBase

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class UmlPage(PageBase):
    title: ClassVar[str] = "UML"
    icon: ClassVar[str] = ":material/schema:"

    @override
    def render(self, session: SessionDto) -> None:
        st.caption(
            "Every class, read from the code now, so it is never out of date. Grey boxes are"
            " parents from another package; `<|--` extends, `..>` is built from."
        )
        model = UmlModel(Path(__file__).resolve().parents[3])
        classes = model.classes()
        top = sorted({c.package.split("/")[0] for c in classes})
        package = st.selectbox(
            "Package", top, index=top.index("workload") if "workload" in top else 0
        )
        inner = [
            package,
            *sorted({c.package for c in classes if c.package.startswith(f"{package}/")}),
        ]
        chosen = st.selectbox(
            "Down to", inner, format_func=lambda p: p if p != package else f"{p} (all)"
        )
        members = st.toggle("Show members", value=True)
        diagram = UmlDiagram.of(classes, chosen, members=members)
        MermaidView.show(diagram, height=900)
        inside = [c for c in classes if c.package == chosen or c.package.startswith(f"{chosen}/")]
        with st.expander(f"The {len(inside)} classes as a table"):
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "class": c.name,
                            "package": c.package,
                            "kind": c.kind,
                            "extends": ", ".join(c.parents),
                            "built from": ", ".join(c.uses),
                        }
                        for c in inside
                    ]
                ),
                hide_index=True,
                width="stretch",
            )
        with st.expander("The Mermaid source"):
            st.code(diagram, language="text")
