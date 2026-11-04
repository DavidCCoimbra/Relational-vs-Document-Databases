"""Counts retried transactions across client threads."""

from __future__ import annotations

from threading import Lock


class ConflictCounter:
    def __init__(self) -> None:
        self._lock = Lock()
        self._count = 0

    def add(self) -> None:
        with self._lock:
            self._count += 1

    def value(self) -> int:
        with self._lock:
            return self._count
