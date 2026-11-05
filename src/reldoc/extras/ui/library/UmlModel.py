from __future__ import annotations

import ast
from typing import TYPE_CHECKING, ClassVar

from reldoc.extras.ui.library.dtos.UmlClassDto import UmlClassDto

if TYPE_CHECKING:
    from pathlib import Path


class UmlModel:
    """Every class of the code, read from the source without importing it."""

    IGNORED_PARENTS: ClassVar[frozenset[str]] = frozenset({"ABC", "Generic", "object"})

    def __init__(self, source: Path) -> None:
        self._source = source

    def classes(self) -> list[UmlClassDto]:
        found = [
            uml
            for path in sorted(self._source.rglob("*.py"))
            if path.name != "__init__.py"
            for uml in self._read(path)
        ]
        names = {uml.name for uml in found}
        return [
            UmlClassDto(
                c.name,
                c.package,
                c.kind,
                c.parents,
                c.members,
                tuple(u for u in c.uses if u in names and u != c.name),
            )
            for c in found
        ]

    def packages(self) -> list[str]:
        return sorted({uml.package.split("/")[0] for uml in self.classes()})

    def _read(self, path: Path) -> list[UmlClassDto]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        package = "/".join(path.relative_to(self._source).parts[:-1])
        return [self._class(node, package) for node in tree.body if isinstance(node, ast.ClassDef)]

    def _class(self, node: ast.ClassDef, package: str) -> UmlClassDto:
        parents = tuple(
            name for base in node.bases if (name := self._name(base)) not in self.IGNORED_PARENTS
        )
        kind = self._kind(node, parents)
        if kind == "dto":
            members = tuple(
                f"{self._name(item.target)}: {ast.unparse(item.annotation)}"
                for item in node.body
                if isinstance(item, ast.AnnAssign)
            )
        else:
            members = tuple(
                f"{item.name}()"
                for item in node.body
                if isinstance(item, ast.FunctionDef | ast.AsyncFunctionDef)
                and not item.name.startswith("_")
            )
        return UmlClassDto(node.name, package, kind, parents, members, self._uses(node))

    @staticmethod
    def _kind(node: ast.ClassDef, parents: tuple[str, ...]) -> str:
        if node.name.startswith("I") and node.name[1:2].isupper():
            return "interface"
        if node.name.endswith("Base"):
            return "abstract"
        if node.name.endswith("Dto"):
            return "dto"
        if any(p in {"Enum", "IntEnum", "StrEnum"} for p in parents):
            return "enum"
        return "class"

    def _uses(self, node: ast.ClassDef) -> tuple[str, ...]:
        """The project types the constructor takes: what the class is built from."""
        for item in node.body:
            if isinstance(item, ast.FunctionDef) and item.name == "__init__":
                arguments = [*item.args.args, *item.args.kwonlyargs]
                return tuple(
                    dict.fromkeys(
                        name.id
                        for argument in arguments
                        if argument.annotation is not None
                        for name in ast.walk(argument.annotation)
                        if isinstance(name, ast.Name)
                    )
                )
        return ()

    @staticmethod
    def _name(node: ast.expr) -> str:
        if isinstance(node, ast.Subscript):
            return UmlModel._name(node.value)
        if isinstance(node, ast.Attribute):
            return node.attr
        if isinstance(node, ast.Name):
            return node.id
        return ast.unparse(node)
