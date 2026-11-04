from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar

from reldoc.extras.ui.sessions.SessionReports import SessionReports

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto
    from reldoc.extras.ui.sessions.SessionCatalog import SessionCatalog


class PageBase(ABC):
    title: ClassVar[str]
    icon: ClassVar[str]

    def __init__(self, catalog: SessionCatalog, manifests_dir: Path) -> None:
        self._catalog = catalog
        self._manifests_dir = manifests_dir

    @abstractmethod
    def render(self, session: SessionDto) -> None: ...

    def _reports(self, session: str) -> SessionReports:
        return SessionReports(self._manifests_dir, session)
