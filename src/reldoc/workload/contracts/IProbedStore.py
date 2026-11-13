from __future__ import annotations

from abc import ABC

from reldoc.workload.contracts.IMovieStore import IMovieStore
from reldoc.workload.contracts.IStoreProbe import IStoreProbe


class IProbedStore(IMovieStore, IStoreProbe, ABC): ...
