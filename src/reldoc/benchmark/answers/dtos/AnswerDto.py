from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class AnswerDto:
    operation: str
    mysql: Any
    mongo: Any

    @property
    def same(self) -> bool:
        return bool(self.mysql == self.mongo)
