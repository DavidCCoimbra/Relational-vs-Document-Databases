from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from collections.abc import Sequence


class BalancedOrder:
    SEED_STEP: ClassVar[int] = 1_000

    @staticmethod
    def require_even(blocks: int) -> None:
        if blocks % 2:
            msg = f"the number of blocks must be even for a balanced order, got {blocks}"
            raise ValueError(msg)

    @staticmethod
    def alternated[T](items: Sequence[T], block: int) -> list[T]:
        return list(items) if block % 2 == 0 else list(reversed(items))

    @staticmethod
    def rotated[T](items: Sequence[T], turn: int) -> tuple[T, ...]:
        offset = turn % len(items)
        return (*items[offset:], *items[:offset])

    @classmethod
    def run_seed(cls, seed: int, run: int) -> int:
        return seed + 1 + cls.SEED_STEP * run
