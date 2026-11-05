from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

import streamlit as st

from reldoc.extras.ui.views.abstracts.PageBase import PageBase
from reldoc.extras.ui.walkthrough.WalkDiagram import WalkDiagram
from reldoc.extras.ui.walkthrough.Walkthroughs import Walkthroughs

if TYPE_CHECKING:
    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto


class WalkthroughPage(PageBase):
    title: ClassVar[str] = "How it works"
    icon: ClassVar[str] = ":material/route:"
    STEP: ClassVar[str] = "walk_step"

    @override
    def render(self, session: SessionDto) -> None:
        st.caption("Follow a command through the layers, one class at a time, with its real code.")
        flow = st.selectbox("Command", list(Walkthroughs.FLOWS), on_change=self._restart)
        steps = Walkthroughs.FLOWS[flow]
        current = min(st.session_state.get(self.STEP, 0), len(steps) - 1)
        back, label, forward = st.columns([1, 6, 1])
        if back.button("← Back", disabled=current == 0, width="stretch"):
            current -= 1
        if forward.button("Next →", disabled=current == len(steps) - 1, width="stretch"):
            current += 1
        st.session_state[self.STEP] = current
        label.progress((current + 1) / len(steps), text=f"Step {current + 1} of {len(steps)}")
        st.graphviz_chart(WalkDiagram.dot(steps, current), width="stretch")
        step = steps[current]
        st.subheader(f"{step.node}  ·  {step.layer}")
        what, why = st.columns(2)
        what.markdown(f"**What happens**\n\n{step.what}")
        why.markdown(f"**Why it is built this way**\n\n{step.why}")
        source = WalkDiagram.source(step)
        if source:
            st.caption(f"`{step.code}`")
            st.container(height=380).code(source, language="python")

    @classmethod
    def _restart(cls) -> None:
        st.session_state[cls.STEP] = 0
