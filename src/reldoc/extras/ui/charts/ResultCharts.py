from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

import altair as alt

from reldoc.benchmark.timing.OperationOrder import OperationOrder

if TYPE_CHECKING:
    import pandas as pd


class ResultCharts:
    SERIES: ClassVar[dict[str, str]] = {
        "MySQL before": "#9ecae1",
        "MySQL after": "#1f77b4",
        "MongoDB before": "#a1d99b",
        "MongoDB after": "#2ca02c",
        "MySQL": "#1f77b4",
        "MongoDB": "#2ca02c",
        "A": "#9e9e9e",
        "B": "#ff7f0e",
    }
    LABELS: ClassVar[dict[str, str]] = {"mysql": "MySQL", "mongo": "MongoDB"}

    @classmethod
    def grouped_bars(
        cls, frame: pd.DataFrame, *, category: str, value: str, series: str, title: str
    ) -> alt.Chart:
        names = [name for name in cls.SERIES if name in set(frame[series])]
        chart: alt.Chart = (
            alt.Chart(frame, title=title)
            .mark_bar()
            .encode(
                y=alt.Y(
                    f"{category}:N",
                    title=None,
                    sort=OperationOrder.sort([str(c) for c in frame[category]]),
                ),
                yOffset=alt.YOffset(f"{series}:N", sort=names),
                x=alt.X(f"{value}:Q", title=value),
                color=alt.Color(
                    f"{series}:N",
                    scale=alt.Scale(domain=names, range=[cls.SERIES[n] for n in names]),
                    legend=alt.Legend(orient="bottom", title=None),
                ),
                tooltip=[category, series, alt.Tooltip(f"{value}:Q", format=".2f")],
            )
        )
        return chart

    @classmethod
    def lines(
        cls, frame: pd.DataFrame, *, x: str, value: str, series: str, title: str
    ) -> alt.Chart:
        names = [name for name in cls.SERIES if name in set(frame[series])]
        chart: alt.Chart = (
            alt.Chart(frame, title=title)
            .mark_line(point=True)
            .encode(
                x=alt.X(f"{x}:O", title=x),
                y=alt.Y(f"{value}:Q", title=value),
                color=alt.Color(
                    f"{series}:N",
                    scale=alt.Scale(domain=names, range=[cls.SERIES[n] for n in names]),
                    legend=alt.Legend(orient="bottom", title=None),
                ),
                tooltip=[x, series, alt.Tooltip(f"{value}:Q", format=".1f")],
            )
        )
        return chart

    @classmethod
    def series_name(cls, target: str, state: str | None = None) -> str:
        label = cls.LABELS.get(target, target)
        return f"{label} {state}" if state else label
