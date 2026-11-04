"""Naming rules of the project, checked on the source (like NetArchTest/ArchUnit).

Reads every module with `ast`, without importing it, so a layer that does not import yet is still
checked. Each test lists every violation at once.

1. One class per file, named like the file. A file may instead hold only `type` aliases.
2. An ABC with only abstract methods is an interface: `ISomething`.
   An ABC that carries code is a base: `SomethingBase`.
3. A class that implements a role ends with that role: `TmdbExtractor`, `DoctorCommand`.
4. `...Dto` is a dataclass with no methods, and such a dataclass ends with `Dto`.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import ClassVar

import pytest

SOURCE = Path(__file__).parents[3] / "src" / "reldoc"

PENDING: set[str] = set()
"""Top-level packages not rebuilt yet: remove each one as it is done."""

ROLES: dict[str, str] = {
    "IExtractor": "Extractor",
    "ITransformer": "Transformer",
    "ILoader": "Loader",
    "CommandBase": "Command",
    "StateBenchCommandBase": "Command",
    "HealthCheckBase": "HealthCheck",
    "ConnectionBase": "Connection",
    "QualityCheckBase": "Check",
    "EngineKitBase": "EngineKit",
    "BatchLoaderBase": "Loader",
    "LoadPlanBase": "LoadPlan",
    "IMovieReader": "Reader",
    "IMovieWriter": "Writer",
    "IMovieStore": "Store",
    "IStoreProbe": "Probe",
    "IProbedStore": "Store",
    "ComposedStoreBase": "Store",
    "IIndexManager": "IndexManager",
    "IStoredAverage": "StoredAverage",
    "IPlanCapture": "PlanCapture",
    "IVerifyReader": "VerifyReader",
    "IMeasurement": "Measurement",
    "IRunObserver": "RunObserver",
    "IClientExecution": "ClientExecution",
    "StateChangeBase": "StateChange",
    "ILoadObserver": "LoadObserver",
    "PageBase": "Page",
}
"""Base or interface -> the suffix every class that extends it must end with."""

KIND_FOLDERS: dict[str, tuple[str, ...]] = {
    "interface": ("contracts",),
    "abstract": ("abstracts",),
    "dto": ("dtos", "results"),
    "enum": ("enums",),
}
"""Each kind of supporting type -> the folders it may live in."""

TRANSFER_SUFFIXES = ("Dto", "Command", "Query")

VALUE_OBJECTS = {"Rating", "GeoPoint", "Settings"}
"""Dataclasses that only carry data but are a value of the domain or the configuration, read
everywhere by that name: `Rating(4.0)`, `Settings.load()`."""
"""A dataclass with no methods only carries data: a DTO, or the command or query of an operation."""


class Module:
    """One source file, parsed."""

    INTERFACE: ClassVar[re.Pattern[str]] = re.compile(r"^I[A-Z]")

    def __init__(self, path: Path) -> None:
        self.path = path
        self.name = str(path.relative_to(SOURCE))
        self.tree = ast.parse(path.read_text(encoding="utf-8"))
        self.classes = [node for node in self.tree.body if isinstance(node, ast.ClassDef)]

    @staticmethod
    def base_names(node_class: ast.ClassDef) -> list[str]:
        """`ConnectionBase["Engine"]` and `abc.ABC` count as `ConnectionBase` and `ABC`."""
        names = []
        for base in node_class.bases:
            node = base.value if isinstance(base, ast.Subscript) else base
            if isinstance(node, ast.Name):
                names.append(node.id)
            elif isinstance(node, ast.Attribute):
                names.append(node.attr)
        return names

    @staticmethod
    def methods(node_class: ast.ClassDef) -> list[ast.FunctionDef]:
        return [node for node in node_class.body if isinstance(node, ast.FunctionDef)]

    @staticmethod
    def decorators(node: ast.ClassDef | ast.FunctionDef) -> set[str]:
        names = set()
        for decorator in node.decorator_list:
            target = decorator.func if isinstance(decorator, ast.Call) else decorator
            if isinstance(target, ast.Name):
                names.add(target.id)
            elif isinstance(target, ast.Attribute):
                names.add(target.attr)
        return names

    @classmethod
    def only_derived(cls, node_class: ast.ClassDef) -> bool:
        """Only what describes its own data: properties, a record of itself, the check of its
        fields (`__post_init__`) and named constructors (class or static methods)."""
        allowed_decorators = {"property", "classmethod", "staticmethod"}
        allowed_names = {"record", "to_dict", "__post_init__"}
        return all(
            cls.decorators(f) & allowed_decorators or f.name in allowed_names
            for f in cls.methods(node_class)
        )

    def only_type_aliases(self) -> bool:
        """`type X = ...` aliases, or `X = NewType("X", ...)` distinct types."""
        return any(
            isinstance(node, ast.TypeAlias)
            or (
                isinstance(node, ast.Assign)
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id == "NewType"
            )
            for node in self.tree.body
        )

    def kind(self) -> str:
        if self.INTERFACE.match(self.path.stem):
            return "interface"
        if self.path.stem.endswith("Base"):
            return "abstract"
        if self.path.stem.endswith("Dto"):
            return "dto"
        if any(
            base in {"Enum", "StrEnum", "IntEnum"}
            for c in self.classes
            for base in self.base_names(c)
        ):
            return "enum"
        return "class"


def modules() -> list[Module]:
    return [
        Module(path)
        for path in sorted(SOURCE.rglob("*.py"))
        if path.name != "__init__.py"
        and "__pycache__" not in path.parts
        and path.relative_to(SOURCE).parts[0] not in PENDING
    ]


def report(violations: list[str]) -> str:
    return "\n" + "\n".join(violations)


MODULES = modules()


def test_one_class_per_file_named_like_the_file() -> None:
    violations = [
        f"{m.name}: classes {[c.name for c in m.classes]}, expected ['{m.path.stem}']"
        for m in MODULES
        if [c.name for c in m.classes] != [m.path.stem]
        and not (not m.classes and m.only_type_aliases())
    ]

    assert not violations, report(violations)


def test_abstract_classes_are_interfaces_or_bases() -> None:
    violations = []
    for m in MODULES:
        for cls in m.classes:
            if "ABC" not in Module.base_names(cls):
                continue
            methods = Module.methods(cls)
            pure = all("abstractmethod" in Module.decorators(f) for f in methods)
            if pure and not Module.INTERFACE.match(cls.name):
                violations.append(f"{m.name}: {cls.name} has only abstract methods: I{cls.name}")
            if not pure and not cls.name.endswith("Base"):
                violations.append(f"{m.name}: {cls.name} carries code: {cls.name}Base")

    assert not violations, report(violations)


def test_interfaces_and_bases_are_abstract() -> None:
    violations = [
        f"{m.name}: {cls.name} looks abstract by name but extends {Module.base_names(cls)}"
        for m in MODULES
        for cls in m.classes
        if (Module.INTERFACE.match(cls.name) or cls.name.endswith("Base"))
        and not any(
            b == "ABC" or b.endswith("Base") or Module.INTERFACE.match(b)
            for b in Module.base_names(cls)
        )
    ]

    assert not violations, report(violations)


def test_implementations_end_with_their_role() -> None:
    violations = []
    for m in MODULES:
        for cls in m.classes:
            if Module.INTERFACE.match(cls.name):
                continue  # an interface that joins others is not an implementation of them
            for base in Module.base_names(cls):
                role = ROLES.get(base)
                if role and not cls.name.removesuffix("Base").endswith(role):
                    violations.append(f"{m.name}: {cls.name} extends {base}: ...{role}")

    assert not violations, report(violations)


def test_a_dto_is_a_dataclass_that_only_carries_data() -> None:
    """A DTO may reshape its data (properties, `record()`), never act on anything else."""
    violations = []
    for m in MODULES:
        for cls in m.classes:
            carrier = "dataclass" in Module.decorators(cls) and Module.only_derived(cls)
            if cls.name.endswith("Dto") and not carrier:
                violations.append(
                    f"{m.name}: {cls.name} must be a dataclass that only carries data"
                )
            if (
                carrier
                and not cls.name.endswith(TRANSFER_SUFFIXES)
                and cls.name not in VALUE_OBJECTS
            ):
                violations.append(f"{m.name}: {cls.name} only carries data: {cls.name}Dto")

    assert not violations, report(violations)


def test_each_kind_lives_in_its_folder() -> None:
    """A package of one kind only is that kind's folder already (e.g. `ingestion/batch/`)."""
    kinds: dict[Path, set[str]] = {}
    for m in MODULES:
        kinds.setdefault(m.path.parent, set()).add(m.kind())
    violations = [
        f"{m.name}: a {m.kind()} goes in {'/ or '.join(KIND_FOLDERS[m.kind()])}/"
        for m in MODULES
        if m.kind() in KIND_FOLDERS
        and m.path.parent.name not in KIND_FOLDERS[m.kind()]
        and len(kinds[m.path.parent]) > 1
    ]

    assert not violations, report(violations)


@pytest.mark.parametrize("package", sorted(PENDING))
def test_pending_packages_still_exist(package: str) -> None:
    """A package left in PENDING after it is gone would hide nothing: clean the list."""
    assert (SOURCE / package).is_dir()
