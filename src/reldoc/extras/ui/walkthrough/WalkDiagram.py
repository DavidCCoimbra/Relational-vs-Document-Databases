from __future__ import annotations

import importlib
import inspect
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from reldoc.extras.ui.walkthrough.dtos.WalkStepDto import WalkStepDto


class WalkDiagram:
    COLOURS: ClassVar[dict[str, str]] = {
        "current": "#ff7f0e",
        "done": "#fde0c5",
        "next": "#ffffff",
        "entry": "#d6f5d6",
        "exit": "#ffe0b2",
    }

    @classmethod
    def dot(cls, steps: list[WalkStepDto], current: int) -> str:
        """The packages as boxes inside their layer, the steps inside them; `current` lit."""
        places: dict[str, dict[str, list[int]]] = {}
        for index, step in enumerate(steps):
            layer, package = cls.place(step)
            places.setdefault(layer, {}).setdefault(package, []).append(index)
        lines = [
            "digraph walk {",
            '  rankdir=LR; nodesep=0.3; ranksep=0.5; fontname="Helvetica"; fontsize=12;',
            '  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11];',
            '  edge [color="#9e9e9e"];',
        ]
        for layer, packages in places.items():
            boundary = layer in {"entry", "exit"}
            if not boundary:
                lines.append(
                    f'  subgraph "cluster_{layer}" {{'
                    f' label="{layer}"; style="rounded"; color="#9e9e9e"; penwidth=1.5;'
                )
            for package, indexes in packages.items():
                inner = package and not boundary
                if inner:
                    lines.append(
                        f'    subgraph "cluster_{layer}_{package}" {{'
                        f' label="{package}"; style="rounded,dashed"; color="#bdbdbd";'
                    )
                lines.extend(f"      {cls._node(steps[i], i, current)}" for i in indexes)
                if inner:
                    lines.append("    }")
            if not boundary:
                lines.append("  }")
        for index in range(len(steps) - 1):
            colour = "#ff7f0e" if index < current else "#bdbdbd"
            lines.append(f'  n{index} -> n{index + 1} [color="{colour}"];')
        lines.append("}")
        return "\n".join(lines)

    @staticmethod
    def place(step: WalkStepDto) -> tuple[str, str]:
        """The layer and the package inside it, read from the module of the step's code."""
        if step.code is None:
            return step.layer, ""
        parts = step.code.partition(":")[0].split(".")[1:-1]
        if parts and parts[0] == "extras":
            parts = [f"extras.{parts[1]}", *parts[2:]] if len(parts) > 1 else parts
        return parts[0], "/".join(parts[1:])

    @classmethod
    def source(cls, step: WalkStepDto) -> str | None:
        if step.code is None:
            return None
        module, _, name = step.code.partition(":")
        target: object = importlib.import_module(module)
        for part in name.split("."):
            target = getattr(target, part)
        return inspect.getsource(target)  # type: ignore[arg-type]

    @classmethod
    def _node(cls, step: WalkStepDto, index: int, current: int) -> str:
        if index == current:
            fill, pen = cls.COLOURS["current"], "bold"
        elif step.layer in {"entry", "exit"}:
            fill, pen = cls.COLOURS[step.layer], "solid"
        else:
            fill, pen = cls.COLOURS["done" if index < current else "next"], "solid"
        label = step.node.replace('"', "'")
        return f'n{index} [label="{label}", fillcolor="{fill}", style="rounded,filled,{pen}"];'
