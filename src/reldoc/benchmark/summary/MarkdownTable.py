from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from collections.abc import Sequence


class MarkdownTable:
    SAME_WITHIN: ClassVar[float] = 1.1

    @staticmethod
    def of(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
        widths = [
            max(len(str(cell)) for cell in column) for column in zip(header, *rows, strict=True)
        ]
        lines = [
            "| "
            + " | ".join(str(cell).ljust(width) for cell, width in zip(row, widths, strict=True))
            + " |"
            for row in (header, *rows)
        ]
        lines.insert(1, "|" + "|".join("-" * (width + 2) for width in widths) + "|")
        return "\n".join(lines)

    @staticmethod
    def number(value: float | None, digits: int = 2) -> str:
        return "-" if value is None else f"{value:.{digits}f}"

    @staticmethod
    def factor(before: float | None, after: float | None) -> str:
        if before is None or after is None or after <= 0:
            return "-"
        ratio = before / after
        if 1 / MarkdownTable.SAME_WITHIN < ratio < MarkdownTable.SAME_WITHIN:
            return "same"
        return f"{ratio:.1f}x faster" if ratio > 1 else f"{1 / ratio:.1f}x slower"
