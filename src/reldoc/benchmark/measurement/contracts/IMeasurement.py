from __future__ import annotations

from abc import ABC, abstractmethod


class IMeasurement[T](ABC):
    @abstractmethod
    def run(self) -> T: ...
