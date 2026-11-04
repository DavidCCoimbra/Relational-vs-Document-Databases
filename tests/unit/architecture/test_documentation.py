"""Every package explains what it holds and why, and that explanation stays true.

1. Every folder of `src/reldoc` with Python code has an `__init__.py` with a docstring.
2. Every class a docstring names in backticks (e.g. `QualityGate`) still exists, so renaming a
   class without updating the docs fails here.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

SOURCE = Path(__file__).parents[3] / "src" / "reldoc"

PENDING: set[str] = set()
"""Top-level packages not rebuilt yet, as in `test_naming.py`."""

CLASS_NAME = re.compile(r"`([A-Z][A-Za-z0-9]*[a-z][A-Za-z0-9]*)`")
"""A backticked CamelCase word: `QualityGate`, `IExtractor`. Not `RELDOC_` or `ERROR`."""

PYTHON_NAMES = {"None", "True", "False"}
"""Backticked words that are Python, not classes of the project."""


def packages() -> list[Path]:
    return sorted(
        folder
        for folder in [SOURCE, *SOURCE.rglob("*")]
        if folder.is_dir()
        and folder.name != "__pycache__"
        and any(folder.glob("*.py"))
        and (folder == SOURCE or folder.relative_to(SOURCE).parts[0] not in PENDING)
    )


def docstring(package: Path) -> str | None:
    init = package / "__init__.py"
    if not init.exists():
        return None
    return ast.get_docstring(ast.parse(init.read_text(encoding="utf-8")))


def module_names() -> set[str]:
    """Every module, plus the distinct types (`NewType`) and aliases defined in one."""
    names = set()
    for path in SOURCE.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        names.add(path.stem)
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.TypeAlias):
                names.add(node.name.id)
            elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                func = node.value.func
                if isinstance(func, ast.Name) and func.id == "NewType":
                    names.update(t.id for t in node.targets if isinstance(t, ast.Name))
    return names


def name(package: Path) -> str:
    return str(package.relative_to(SOURCE.parent))


def test_every_package_says_what_it_holds_and_why() -> None:
    missing = [name(package) for package in packages() if not docstring(package)]

    assert not missing, "\nno __init__.py with a docstring:\n" + "\n".join(missing)


def test_the_classes_named_in_the_docs_still_exist() -> None:
    known = module_names() | PYTHON_NAMES
    stale = [
        f"{name(package)}: `{cls}`"
        for package in packages()
        for cls in CLASS_NAME.findall(docstring(package) or "")
        if cls not in known
    ]

    assert not stale, "\nnamed in a docstring but no longer exists:\n" + "\n".join(stale)
