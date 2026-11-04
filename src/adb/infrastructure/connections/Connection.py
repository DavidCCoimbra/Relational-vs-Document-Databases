from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from types import TracebackType


class Connection[T](ABC):
    def __init__(self) -> None:
        self._resource: T | None = None

    @abstractmethod
    def _open(self) -> T:
        """Creates the client."""

    @abstractmethod
    def _close(self, resource: T) -> None:
        """Releases the client and its pool."""

    def open(self) -> T:
        if self._resource is None:
            self._resource = self._open()
        return self._resource

    def close(self) -> None:
        if self._resource is not None:
            self._close(self._resource)
            self._resource = None

    def __enter__(self) -> T:
        return self.open()

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()
