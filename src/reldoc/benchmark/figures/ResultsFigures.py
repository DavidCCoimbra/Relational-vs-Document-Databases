from __future__ import annotations

import statistics
from typing import TYPE_CHECKING, ClassVar

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from reldoc.benchmark.summary.ReportReadings import ReportReadings
from reldoc.benchmark.summary.ReportShelf import ReportShelf
from reldoc.benchmark.timing.OperationOrder import OperationOrder
from reldoc.framework.core.config.enums.Target import Target

if TYPE_CHECKING:
    from pathlib import Path

    from matplotlib.figure import Figure


class ResultsFigures:
    FORMATS: ClassVar[tuple[str, ...]] = ("pdf", "png")
    COLOURS: ClassVar[dict[Target, str]] = {Target.MYSQL: "#00758f", Target.MONGO: "#4faa41"}

    def __init__(self, shelf: ReportShelf, directory: Path) -> None:
        self._shelf = shelf
        self._directory = directory

    def draw(self) -> list[Path]:
        figures = {
            "query-times": self._query_times(),
            "ingestion": self._ingestion(),
            "storage": self._storage(),
            "concurrency": self._concurrency(),
        }
        self._directory.mkdir(parents=True, exist_ok=True)
        saved: list[Path] = []
        for name, figure in figures.items():
            if figure is None:
                continue
            for extension in self.FORMATS:
                path = self._directory / f"{name}.{extension}"
                figure.savefig(path, bbox_inches="tight", dpi=150)
                saved.append(path)
            plt.close(figure)
        return saved

    def _query_times(self) -> Figure | None:
        before = ReportReadings.time_medians(
            self._shelf.latest("*_time-*.json", lambda r: not ReportShelf.optimized(r))
        )
        after = ReportReadings.time_medians(
            self._shelf.latest("*_time-*.json", ReportShelf.optimized)
        )
        if not before and not after:
            return None
        operations = OperationOrder.sort([op for state in (before, after) for op, _ in state])
        series = [
            (f"{target.label} {label}", medians, target, alpha)
            for target in Target.all()
            for label, medians, alpha in (("before", before, 0.45), ("after", after, 1.0))
            if medians
        ]
        figure, axes = plt.subplots(figsize=(10, 5))
        width = 0.8 / len(series)
        positions = np.arange(len(operations))
        for index, (name, medians, target, alpha) in enumerate(series):
            values = [medians.get((op, target), np.nan) for op in operations]
            axes.bar(
                positions + index * width, values, width, label=name,
                color=self.COLOURS[target], alpha=alpha,
            )  # fmt: skip
        axes.set_xticks(positions + width * (len(series) - 1) / 2, operations)
        axes.set_yscale("log")
        axes.set_ylabel("median time per call (ms, log scale)")
        axes.set_title("Time of each query and write, before and after optimizing")
        axes.legend(ncols=2)
        axes.grid(axis="y", alpha=0.3)
        return figure

    def _ingestion(self) -> Figure | None:
        seconds = ReportReadings.load_seconds(self._shelf.latest_etl())
        if not seconds:
            return None
        figure, axes = plt.subplots(figsize=(5, 4))
        targets = list(seconds)
        medians = [statistics.median(seconds[target]) for target in targets]
        axes.bar([t.label for t in targets], medians, color=[self.COLOURS[t] for t in targets])
        for position, value in enumerate(medians):
            axes.annotate(f"{value:.1f} s", (position, value), ha="center", va="bottom")
        axes.set_ylabel("load time (s)")
        axes.set_title("Loading the same data into each database")
        return figure

    def _storage(self) -> Figure | None:
        sizes = {
            label: ReportReadings.storage_mb(self._shelf.latest(f"*_storage-{label}-*.json"))
            for label in ("baseline", "optimized")
        }
        if not any(sizes.values()):
            return None
        figure, axes = plt.subplots(figsize=(7, 4))
        labels, data, indexes, colours = [], [], [], []
        for target in Target.all():
            for label, by_target in sizes.items():
                if target in by_target:
                    labels.append(f"{target.label}\n{label}")
                    data.append(by_target[target][0])
                    indexes.append(by_target[target][1])
                    colours.append(self.COLOURS[target])
        axes.bar(labels, data, color=colours, alpha=0.45, label="data")
        axes.bar(labels, indexes, bottom=data, color=colours, label="indexes")
        axes.set_ylabel("MB")
        axes.set_title("Space taken by data and indexes")
        axes.legend()
        return figure

    def _concurrency(self) -> Figure | None:
        states = {
            "before": ReportReadings.throughput(
                self._shelf.latest("*_concurrency-*.json", lambda r: not ReportShelf.optimized(r))
            ),
            "after": ReportReadings.throughput(
                self._shelf.latest("*_concurrency-*.json", ReportShelf.optimized)
            ),
        }
        choices = sorted({choice for state in states.values() for _, choice, _ in state})
        if not choices:
            return None
        figure, panels = plt.subplots(1, len(choices), figsize=(6 * len(choices), 4), squeeze=False)
        for axes, choice in zip(panels[0], choices, strict=True):
            for target in Target.all():
                for label, throughput in states.items():
                    points = sorted(
                        (clients, ops)
                        for (clients, picked, who), ops in throughput.items()
                        if picked == choice and who == target
                    )
                    if points:
                        clients, ops = zip(*points, strict=True)
                        style = "--" if label == "before" else "-"
                        axes.plot(
                            clients, ops, marker="o", label=f"{target.label} {label}",
                            color=self.COLOURS[target], linestyle=style,
                        )  # fmt: skip
            axes.set_xscale("log", base=2)
            axes.set_xlabel("concurrent clients")
            axes.set_ylabel("operations per second")
            axes.set_title(f"Concurrent clients, {choice} movies")
            axes.legend()
            axes.grid(alpha=0.3)
        return figure
