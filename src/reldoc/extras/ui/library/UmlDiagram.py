from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from reldoc.extras.ui.library.dtos.UmlClassDto import UmlClassDto


class UmlDiagram:
    STEREOTYPES: ClassVar[dict[str, str]] = {
        "interface": "<<interface>>",
        "abstract": "<<abstract>>",
        "dto": "<<dto>>",
        "enum": "<<enumeration>>",
    }
    MAX_MEMBERS: ClassVar[int] = 10

    @classmethod
    def of(cls, classes: list[UmlClassDto], package: str, *, members: bool = True) -> str:
        """One package as a class diagram: its classes, the parents they extend from elsewhere,
        `<|--` for "extends", `..>` for "built from"."""
        inside = [c for c in classes if c.package == package or c.package.startswith(f"{package}/")]
        names = {c.name for c in inside}
        by_name = {c.name: c for c in classes}
        outside = {
            parent
            for c in inside
            for parent in c.parents
            if parent not in names and parent in by_name
        }
        lines = ["classDiagram", "  direction LR"]
        for uml in inside:
            lines.extend(cls._class(uml, members=members))
        for name in sorted(outside):
            lines.append(f"  class {name}:::outside")
        for uml in inside:
            lines.extend(
                f"  {parent} <|-- {uml.name}" for parent in uml.parents if parent in names | outside
            )
            lines.extend(f"  {uml.name} ..> {used}" for used in uml.uses if used in names)
        lines.append("  classDef outside fill:#eeeeee,stroke:#9e9e9e,color:#616161")
        return "\n".join(lines)

    @classmethod
    def _class(cls, uml: UmlClassDto, *, members: bool) -> list[str]:
        shown = list(uml.members[: cls.MAX_MEMBERS]) if members else []
        if members and len(uml.members) > cls.MAX_MEMBERS:
            shown.append(f"and {len(uml.members) - cls.MAX_MEMBERS} more()")
        stereotype = cls.STEREOTYPES.get(uml.kind)
        body = ([f"    {stereotype}"] if stereotype else []) + [
            f"    {cls._member(m)}" for m in shown
        ]
        if not body:
            return [f"  class {uml.name}"]
        return [f"  class {uml.name} {{", *body, "  }"]

    @staticmethod
    def _member(member: str) -> str:
        cleaned = member.replace("[", "~").replace("]", "~").replace("|", " or ")
        return cleaned if cleaned.startswith("and ") else f"+{cleaned}"
