from __future__ import annotations

from abc import ABC, abstractmethod

from reldoc.workload.contracts.IMovieReader import IMovieReader
from reldoc.workload.contracts.IMovieWriter import IMovieWriter


class IMovieStore(IMovieReader, IMovieWriter, ABC):
    @abstractmethod
    def close(self) -> None: ...
