from __future__ import annotations

import re
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from pathlib import Path


class DocLibrary:
    LINK: ClassVar[re.Pattern[str]] = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
    MERMAID: ClassVar[re.Pattern[str]] = re.compile(r"```mermaid\n(.*?)```", re.DOTALL)

    def __init__(self, root: Path) -> None:
        self._root = root

    def pages(self) -> list[str]:
        """Every document, by path from the project root: docs first, then the packages."""
        docs = sorted(str(p.relative_to(self._root)) for p in (self._root / "docs").rglob("*.md"))
        packages = sorted(
            str(p.relative_to(self._root))
            for p in (self._root / "src" / "reldoc").glob("*/README.md")
        )
        return docs + packages

    def blocks(self, page: str) -> list[tuple[str, str]]:
        """The page as ("markdown", text) and ("mermaid", diagram) blocks, in order."""
        text = (self._root / page).read_text(encoding="utf-8")
        found: list[tuple[str, str]] = []
        position = 0
        for match in self.MERMAID.finditer(text):
            found.append(("markdown", self._links(page, text[position : match.start()])))
            found.append(("mermaid", match.group(1)))
            position = match.end()
        found.append(("markdown", self._links(page, text[position:])))
        return [(kind, body) for kind, body in found if body.strip()]

    def _links(self, page: str, text: str) -> str:
        """A link to another document opens it in the app; a link to code shows its path."""
        folder = (self._root / page).parent

        def replace(match: re.Match[str]) -> str:
            label, target = match.group(1), match.group(2)
            if target.startswith(("http://", "https://", "#")):
                return match.group(0)
            path, _, anchor = target.partition("#")
            resolved = (folder / path).resolve()
            try:
                relative = str(resolved.relative_to(self._root.resolve()))
            except ValueError:
                return label
            if resolved.is_dir() and (resolved / "README.md").exists():
                relative = f"{relative}/README.md"
            if relative.endswith(".md"):
                return f"[{label}](?doc={relative}{'#' + anchor if anchor else ''})"
            return f"{label} (`{relative}`)"

        return self.LINK.sub(replace, text)
