from __future__ import annotations

import html
from typing import ClassVar

import streamlit.components.v1 as components


class MermaidView:
    SCRIPT: ClassVar[str] = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"

    @classmethod
    def show(cls, diagram: str, *, height: int | None = None) -> None:
        lines = diagram.count("\n") + 1
        components.html(
            f"""<div class="mermaid">{html.escape(diagram)}</div>
<script src="{cls.SCRIPT}"></script>
<script>mermaid.initialize({{startOnLoad: true, theme: "default", securityLevel: "loose",
  flowchart: {{useMaxWidth: true}}, er: {{useMaxWidth: true}},
  class: {{useMaxWidth: true}}}});</script>""",
            height=height or min(1400, 160 + 34 * lines),
            scrolling=True,
        )
