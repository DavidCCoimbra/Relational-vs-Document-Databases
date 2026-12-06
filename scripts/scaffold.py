# AI-GENERATED. Built after the project, only to try schema changes, queries and writes
# quickly while mirroring the project's own patterns. The project itself never used it:
# it is an extra that makes the repository feel like the scaffolding of Laravel and other
# frameworks (make new, make map, make new-undo).

# ruff: noqa: T201 - a command-line tool: it prints what it changed

from __future__ import annotations

import argparse
import ast
import json
import keyword
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

WORKLOAD = Path("src/reldoc/workload")
READER_CONTRACT = WORKLOAD / "contracts/IMovieReader.py"
WRITER_CONTRACT = WORKLOAD / "contracts/IMovieWriter.py"
COMPOSED = WORKLOAD / "composition/ComposedStoreBase.py"
RESULTS = WORKLOAD / "model/results"
MYSQL_READER = WORKLOAD / "mysql/MySQLMovieReader.py"
MYSQL_WRITER = WORKLOAD / "mysql/MySQLMovieWriter.py"
MYSQL_QUERIES = WORKLOAD / "mysql/MySQLQueries.py"
MYSQL_MAPPER = WORKLOAD / "mysql/MySQLRowMapper.py"
MONGO_READER = WORKLOAD / "mongo/MongoMovieReader.py"
MONGO_WRITER = WORKLOAD / "mongo/MongoMovieWriter.py"
MONGO_PIPELINES = WORKLOAD / "mongo/MongoPipelines.py"
MONGO_MAPPER = WORKLOAD / "mongo/MongoDocumentMapper.py"
PLANNED = Path("src/reldoc/tuning/plans/PlannedOperations.py")
TIMED_STEPS = Path("src/reldoc/benchmark/timing/TimedSteps.py")
COMPOSITION_TEST = Path("tests/unit/workload/composition/test_composition.py")
MOVIES_TABLE = Path("src/reldoc/catalog/mysql/CatalogTables.py")
MOVIES_COLLECTION = Path("src/reldoc/catalog/mongo/MoviesCollection.py")
CELL_PARSER = Path("src/reldoc/catalog/etl/TmdbCellParser.py")
MOVIE_ROWS = Path("src/reldoc/catalog/mysql/CatalogRows.py")
STORE_PROBE = Path("src/reldoc/workload/mysql/MySQLStoreProbe.py")
LISTS = {
    "countries": ("production_countries", "iso_3166_1", "country_id"),
    "languages": ("spoken_languages", "iso_639_1", "language_id"),
}
ETL_TEST = Path("tests/unit/catalog/etl/test_etl.py")
MONGO_PLAN = Path("src/reldoc/ingestion/mongo/MongoLoadPlan.py")
MONGO_COLLECTIONS_DIR = Path("src/reldoc/catalog/mongo")
MONGO_TEST = Path("tests/unit/ingestion/mongo/test_mongo.py")
TABLE_TYPES = {
    "int": ("Integer", '["int", "long", "null"]'),
    "bigint": ("BigInteger", '["int", "long", "null"]'),
    "float": ("Double", '["double", "int", "null"]'),
    "str": ("String(255)", '["string", "null"]'),
    "bool": ("Boolean", '["bool", "null"]'),
}
CATALOG_TABLES_TEST = Path("tests/unit/catalog/mysql/test_mysql.py")
SCHEMA_TEST = Path("tests/unit/ingestion/mysql/test_mysql.py")
EQUIVALENCE_TEST = Path("tests/unit/ingestion/test_load_plan_equivalence.py")
MOVIE_FIXTURES = (Path("tests/unit/catalog/conftest.py"), Path("tests/unit/ingestion/conftest.py"))
MOVIES_TRANSFORMER = Path("src/reldoc/catalog/etl/BuildMoviesTransformer.py")
MYSQL_VERIFY = Path("src/reldoc/ingestion/verify/MySQLVerifyReader.py")
MONGO_VERIFY = Path("src/reldoc/ingestion/verify/MongoVerifyReader.py")
COLUMN_TYPES = {
    "int": ("Integer", "int", "Int64"),
    "bigint": ("BigInteger", "long", "Int64"),
    "float": ("Double", "double", "Float64"),
    "str": ("String(255)", "string", "string"),
    "bool": ("Boolean", "bool", "boolean"),
}

KNOWN_TYPES = {
    "UserId": "reldoc.workload.model.Ids",
    "MovieId": "reldoc.workload.model.Ids",
    "PersonId": "reldoc.workload.model.Ids",
    "GenreId": "reldoc.workload.model.Ids",
    "Rating": "reldoc.workload.model.Rating",
    "GeoPoint": "reldoc.workload.model.GeoPoint",
}
COLLECTIONS = ("movies", "ratings", "users", "credits")
MONGO_COLLECTIONS = {"people": ("reldoc.credits.mongo.PeopleCollection", "PeopleCollection")}
IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]*$")
CLASS_NAME = re.compile(r"^[A-Z][A-Za-z0-9]*Dto$")
OPERATION = re.compile(r"^R\d+$")
FIRST_PRIVATE = re.compile(r"^    def _(?!_)")
DECORATOR = re.compile(r"^    @")
CLASS_MEMBER = re.compile(r"^    (@|def )")


class ScaffoldError(Exception):
    pass


@dataclass(frozen=True)
class Parameter:
    name: str
    annotation: str
    keyword_only: bool


@dataclass(frozen=True)
class Signature:
    parameters: tuple[Parameter, ...]

    @classmethod
    def parse(cls, text: str, *, guess: bool = False) -> Signature:
        parameters: list[Parameter] = []
        keyword_only = False
        for item in split_top_level(text):
            if item == "*":
                keyword_only = True
                continue
            name, annotation = split_item(item)
            if not annotation and guess:
                annotation = guessed_type(name)
            if not valid_name(name):
                msg = f"'{name}' is not a usable name: lowercase, digits and _, not a Python word"
                raise ScaffoldError(msg)
            if not annotation or " " in annotation:
                msg = f"write each one as 'name: type', got '{item}'"
                raise ScaffoldError(msg)
            parameters.append(Parameter(name, annotation, keyword_only))
        return cls(tuple(parameters))

    def declaration(self) -> str:
        parts: list[str] = []
        marked = False
        for parameter in self.parameters:
            if parameter.keyword_only and not marked:
                parts.append("*")
                marked = True
            parts.append(f"{parameter.name}: {parameter.annotation}")
        return ", ".join(parts)

    def call(self) -> str:
        return ", ".join(
            f"{p.name}={p.name}" if p.keyword_only else p.name for p in self.parameters
        )

    def after(self, first: str) -> str:
        rest = self.declaration()
        return f"{first}, {rest}" if rest else first

    def test_arguments(self) -> tuple[tuple[str, ...], dict[str, str]]:
        positional = tuple(p.name for p in self.parameters if not p.keyword_only)
        keywords = {p.name: p.name for p in self.parameters if p.keyword_only}
        return positional, keywords

    def types(self) -> set[str]:
        names: set[str] = set()
        for parameter in self.parameters:
            names |= set(re.findall(r"\b[A-Z]\w*\b", parameter.annotation))
        return names & KNOWN_TYPES.keys()


def split_top_level(text: str) -> list[str]:
    items, depth, current = [], 0, ""
    for char in text:
        if char in "[(":
            depth += 1
        elif char in "])":
            depth -= 1
        if char == "," and depth == 0:
            items.append(current.strip())
            current = ""
        else:
            current += char
    if current.strip():
        items.append(current.strip())
    return items


def split_item(item: str) -> tuple[str, str]:
    name, separator, annotation = item.partition(":")
    if not separator:
        name, _, annotation = item.strip().partition(" ")
    return name.strip(), annotation.strip()


def valid_name(name: str) -> bool:
    return bool(IDENTIFIER.match(name)) and not keyword.iskeyword(name)


TEXT_NAMES = {"language", "genre", "title", "name", "country", "status", "original_language"}
WHOLE_NAMES = {"year", "runtime", "budget", "revenue", "movies", "ratings", "users", "people"}
DECIMAL_NAMES = {"rating", "rating_sum", "tmdb_vote_average", "tmdb_popularity", "popularity"}


def guessed_type(name: str) -> str:
    if name in TEXT_NAMES:
        return "str"
    if name in DECIMAL_NAMES or name.startswith(("avg", "average", "mean", "ratio")):
        return "float"
    if name.endswith(("_sum", "_avg", "_average", "_ratio")):
        return "float"
    if name in WHOLE_NAMES or name.endswith("_id") or "count" in name or "total" in name:
        return "int"
    return "str"


def parse_fields(text: str) -> tuple[Parameter, ...]:
    fields = Signature.parse(text, guess=True).parameters
    if not fields:
        msg = "the result needs at least one field"
        raise ScaffoldError(msg)
    return fields


def snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def pascal(name: str) -> str:
    return "".join(part.capitalize() for part in name.split("_"))


class SourceFile:
    def __init__(self, root: Path, path: Path) -> None:
        self.path = path
        self._full = root / path
        if not self._full.exists():
            msg = f"{path} not found under {root}"
            raise ScaffoldError(msg)
        self.lines = self._full.read_text(encoding="utf-8").splitlines()

    def text(self) -> str:
        return "\n".join(self.lines) + "\n"

    def write(self) -> None:
        self._full.write_text(self.text(), encoding="utf-8")

    def require_absent(self, pattern: str, what: str) -> None:
        if any(re.search(pattern, line) for line in self.lines):
            msg = f"{what} already exists in {self.path}"
            raise ScaffoldError(msg)

    def append_to_class(self, block: list[str]) -> None:
        while self.lines and not self.lines[-1].strip():
            self.lines.pop()
        self.lines += ["", *block]

    def insert_before_private(self, block: list[str]) -> None:
        index = next((i for i, line in enumerate(self.lines) if FIRST_PRIVATE.match(line)), None)
        if index is None:
            self.append_to_class(block)
            return
        while index > 0 and DECORATOR.match(self.lines[index - 1]):
            index -= 1
        self.lines[index:index] = [*block, ""]

    def insert_after_last(self, marker: str, block: list[str]) -> None:
        matches = [i for i, line in enumerate(self.lines) if marker in line]
        if not matches:
            msg = f"'{marker}' not found in {self.path}"
            raise ScaffoldError(msg)
        index = matches[-1] + 1
        while index < len(self.lines) and self.lines[index].strip():
            index += 1
        self.lines[index:index] = ["", *block]

    def insert_before_first_member(self, block: list[str]) -> None:
        index = next((i for i, line in enumerate(self.lines) if CLASS_MEMBER.match(line)), None)
        if index is None:
            msg = f"no method found in {self.path}"
            raise ScaffoldError(msg)
        self.lines[index:index] = block

    def insert_before_last(self, line: str, block: list[str]) -> None:
        matches = [i for i, current in enumerate(self.lines) if current == line]
        if not matches:
            msg = f"'{line.strip()}' not found in {self.path}"
            raise ScaffoldError(msg)
        self.lines[matches[-1] : matches[-1]] = block

    def insert_near(self, anchor: str, block: list[str], *, after: bool = False) -> None:
        matches = [i for i, line in enumerate(self.lines) if line.strip() == anchor]
        if len(matches) != 1:
            msg = f"'{anchor}' not found once in {self.path}"
            raise ScaffoldError(msg)
        index = matches[0]
        indent = self.lines[index][: len(self.lines[index]) - len(self.lines[index].lstrip())]
        lines = [f"{indent}{line}" if line else "" for line in block]
        position = index + 1 if after else index
        self.lines[position:position] = lines

    def insert_after_each(self, anchor: str, line: str) -> None:
        found = [i for i, current in enumerate(self.lines) if current.strip() == anchor]
        if not found:
            msg = f"'{anchor}' not found in {self.path}"
            raise ScaffoldError(msg)
        for index in reversed(found):
            indent = self.lines[index][: len(self.lines[index]) - len(self.lines[index].lstrip())]
            self.lines.insert(index + 1, f"{indent}{line}")

    def extend_braces(self, marker: str, item: str) -> None:
        for index, line in enumerate(self.lines):
            if marker in line:
                closing = line.index("}", line.index(marker))
                self.lines[index] = f"{line[:closing]}, {item}{line[closing:]}"
                return
        msg = f"'{marker}' not found in {self.path}"
        raise ScaffoldError(msg)

    def insert_in_list(self, marker: str, after: str, item: str) -> None:
        for index, line in enumerate(self.lines):
            if marker in line and line.endswith("]"):
                self.lines[index] = line.replace(after, f"{after}, {item}", 1)
                return

    def append_to_list(self, marker: str, item: str) -> None:
        found = [i for i, line in enumerate(self.lines) if marker in line and line.endswith("]")]
        if len(found) > 1:
            msg = f"the list with {marker} found more than once in {self.path}"
            raise ScaffoldError(msg)
        if found:
            self.lines[found[0]] = f"{self.lines[found[0]][:-1]}, {item}]"

    def insert_after_line(self, line: str, block: list[str]) -> None:
        if line not in self.lines:
            msg = f"'{line.strip()}' not found in {self.path}"
            raise ScaffoldError(msg)
        index = self.lines.index(line) + 1
        self.lines[index:index] = block

    def insert_before_line(self, line: str, block: list[str]) -> None:
        if line not in self.lines:
            msg = f"'{line.strip()}' not found in {self.path}"
            raise ScaffoldError(msg)
        index = self.lines.index(line)
        self.lines[index:index] = block

    def replace_line(self, pattern: str, line: str, what: str) -> None:
        matches = [i for i, current in enumerate(self.lines) if re.search(pattern, current)]
        if len(matches) != 1:
            msg = f"{what} not found once in {self.path}"
            raise ScaffoldError(msg)
        self.lines[matches[0]] = line

    def insert_before_closing(self, next_start: str, line: str) -> None:
        index = next(
            (i for i, current in enumerate(self.lines) if current.startswith(next_start)), None
        )
        if index is None:
            msg = f"'{next_start}' not found in {self.path}"
            raise ScaffoldError(msg)
        while index > 0 and self.lines[index - 1] != "]":
            index -= 1
        self.lines.insert(index - 1, line)

    def import_name(self, module: str, name: str, *, type_checking: bool) -> None:
        prefix = f"from {module} import "
        for line in self.lines:
            if line.strip().startswith(prefix):
                imported = {part.strip() for part in line.strip()[len(prefix) :].split(",")}
                if name in imported:
                    return
        statement = f"{prefix}{name}"
        if type_checking:
            self._import_in_type_checking(statement)
        else:
            last = max(i for i, line in enumerate(self.lines) if line.startswith("from reldoc."))
            self.lines.insert(last + 1, statement)

    def _import_in_type_checking(self, statement: str) -> None:
        if "if TYPE_CHECKING:" not in self.lines:
            last = max(
                i for i, line in enumerate(self.lines) if line.startswith(("from ", "import "))
            )
            self.lines[last + 1 : last + 1] = ["", "if TYPE_CHECKING:", f"    {statement}"]
            self._import_typing("TYPE_CHECKING")
            return
        index = self.lines.index("if TYPE_CHECKING:") + 1
        while index < len(self.lines) and (
            not self.lines[index].strip() or self.lines[index].startswith("    ")
        ):
            index += 1
        while not self.lines[index - 1].strip():
            index -= 1
        self.lines.insert(index, f"    {statement}")

    def _import_typing(self, name: str) -> None:
        for i, line in enumerate(self.lines):
            if line.startswith("from typing import "):
                names = [part.strip() for part in line[len("from typing import ") :].split(",")]
                if name not in names:
                    self.lines[i] = "from typing import " + ", ".join(sorted([*names, name]))
                return
        self.lines.insert(2, f"from typing import {name}")


class Scaffold:
    def __init__(self, root: Path) -> None:
        self._root = root
        self._files: dict[Path, SourceFile] = {}
        self._created: dict[Path, str] = {}
        self.todo: list[str] = []

    def file(self, path: Path) -> SourceFile:
        if path not in self._files:
            self._files[path] = SourceFile(self._root, path)
        return self._files[path]

    def create(self, path: Path, content: str) -> None:
        if (self._root / path).exists():
            msg = f"{path} already exists"
            raise ScaffoldError(msg)
        self._created[path] = content

    def import_types(self, path: Path, signature: Signature) -> None:
        for name in sorted(signature.types()):
            self.file(path).import_name(KNOWN_TYPES[name], name, type_checking=True)

    def changed_files(self) -> list[Path]:
        return sorted(self._files)

    def created_files(self) -> list[Path]:
        return sorted(self._created)

    def changed(self) -> list[Path]:
        return sorted([*self._created, *self._files])

    def save(self) -> None:
        for path, content in self._created.items():
            (self._root / path).write_text(content, encoding="utf-8")
        for source in self._files.values():
            source.write()


@dataclass(frozen=True)
class Read:
    operation: str
    name: str
    dto: str
    fields: tuple[Parameter, ...]
    signature: Signature
    planned: str
    collection: str
    sql: tuple[str, ...] = ()
    pipeline: str = ""

    @property
    def mapper(self) -> str:
        return snake(self.dto.removesuffix("Dto"))

    @property
    def constant(self) -> str:
        return self.name.upper()

    @property
    def dto_module(self) -> str:
        return f"reldoc.workload.model.results.{self.dto}"

    @property
    def header(self) -> str:
        return f"    def {self.name}({self.signature.after('self')}) -> list[{self.dto}]:"


def add_read(scaffold: Scaffold, read: Read) -> None:
    scaffold.create(RESULTS / f"{read.dto}.py", dto_source(read.dto, read.fields))
    add_read_contract(scaffold, read)
    add_mysql_read(scaffold, read)
    add_mongo_read(scaffold, read)
    add_read_plan(scaffold, read)
    add_test_entry(scaffold, "WRITES: list", read.name, read.signature)
    field_list = ", ".join(field.name for field in read.fields)
    if not read.sql:
        scaffold.todo += [
            f"{MYSQL_QUERIES}: write the SQL of {read.constant}, a column per field ({field_list})",
            f"{MONGO_PIPELINES}: write {read.name}(), ending in a $project with the same fields",
            f"{MONGO_READER}: check that {read.name} starts from self._{read.collection}",
        ]
    scaffold.todo += [
        f"then: make answers, to compare both databases on {read.operation}",
    ]


def add_read_contract(scaffold: Scaffold, read: Read) -> None:
    contract = scaffold.file(READER_CONTRACT)
    contract.require_absent(rf"def {read.name}\(", f"read '{read.name}'")
    contract.import_name(read.dto_module, read.dto, type_checking=True)
    scaffold.import_types(READER_CONTRACT, read.signature)
    contract.append_to_class(["    @abstractmethod", f"{read.header} ..."])

    composed = scaffold.file(COMPOSED)
    composed.import_name(read.dto_module, read.dto, type_checking=True)
    scaffold.import_types(COMPOSED, read.signature)
    composed.insert_after_last(
        "self._reader.",
        [
            "    @override",
            read.header,
            f"        return self._reader.{read.name}({read.signature.call()})",
        ],
    )


def add_mysql_read(scaffold: Scaffold, read: Read) -> None:
    queries = scaffold.file(MYSQL_QUERIES)
    queries.require_absent(rf"^    {read.constant}:", f"query constant {read.constant}")
    declaration = f"    {read.constant}: ClassVar[TextClause] = text("
    if read.sql:
        lines = [declaration, *(f'        "{line}"' for line in read.sql), "    )"]
    else:
        lines = [f'{declaration}"")']
    queries.insert_before_first_member(lines)

    mapper = scaffold.file(MYSQL_MAPPER)
    mapper.require_absent(rf"def {read.mapper}\(", f"mapper '{read.mapper}'")
    mapper.import_name(read.dto_module, read.dto, type_checking=False)
    values = ", ".join(converted(f"row.{field.name}", field.annotation) for field in read.fields)
    mapper.insert_before_private(
        [
            "    @staticmethod",
            f"    def {read.mapper}(row: Row) -> {read.dto}:",
            f"        return {read.dto}({values})",
        ]
    )

    reader = scaffold.file(MYSQL_READER)
    reader.import_name(read.dto_module, read.dto, type_checking=True)
    scaffold.import_types(MYSQL_READER, read.signature)
    params = "None"
    body: list[str] = []
    if read.signature.parameters:
        entries = ", ".join(f'"{p.name}": {p.name}' for p in read.signature.parameters)
        body.append(f"        params = {{{entries}}}")
        params = "params"
    statement = f"MySQLQueries.{read.constant}, {params}, MySQLRowMapper.{read.mapper}"
    reader.insert_before_private(
        ["    @override", read.header, *body, f"        return self._mapped({statement})"]
    )


def add_mongo_read(scaffold: Scaffold, read: Read) -> None:
    pipelines = scaffold.file(MONGO_PIPELINES)
    pipelines.require_absent(rf"def {read.name}\(", f"pipeline '{read.name}'")
    scaffold.import_types(MONGO_PIPELINES, read.signature)
    pipelines.insert_before_private(
        [
            "    @staticmethod",
            f"    def {read.name}({read.signature.declaration()}) -> Pipeline:",
            f"        return {read.pipeline}"
            if read.pipeline
            else "        raise NotImplementedError",
        ]
    )

    mapper = scaffold.file(MONGO_MAPPER)
    mapper.require_absent(rf"def {read.mapper}\(", f"mapper '{read.mapper}'")
    mapper.import_name(read.dto_module, read.dto, type_checking=False)
    keys = ", ".join(converted(f'row["{field.name}"]', field.annotation) for field in read.fields)
    mapper.insert_before_private(
        [
            "    @staticmethod",
            f"    def {read.mapper}(row: MongoDocument) -> {read.dto}:",
            f"        return {read.dto}({keys})",
        ]
    )

    reader = scaffold.file(MONGO_READER)
    if not any(f"self._{read.collection} = " in line for line in reader.lines):
        module, name = MONGO_COLLECTIONS[read.collection]
        reader.import_name(module, name, type_checking=False)
        reader.insert_near(
            "self._credits = database[CreditsCollection.NAME]",
            [f"self._{read.collection} = database[{name}.NAME]"],
            after=True,
        )
    reader.import_name(read.dto_module, read.dto, type_checking=True)
    scaffold.import_types(MONGO_READER, read.signature)
    pipeline = f"MongoPipelines.{read.name}({read.signature.call()})"
    reader.insert_before_private(
        [
            "    @override",
            read.header,
            f"        rows = self._{read.collection}.aggregate({pipeline})",
            f"        return [MongoDocumentMapper.{read.mapper}(row) for row in rows]",
        ]
    )


def add_read_plan(scaffold: Scaffold, read: Read) -> None:
    planned = scaffold.file(PLANNED)
    planned.require_absent(rf'^            "{read.operation}":', f"operation {read.operation}")
    call = f"store.{read.name}"
    if read.signature.parameters:
        call = f"lambda: store.{read.name}({read.planned})"
    planned.insert_before_last("        }", [f'            "{read.operation}": {call},'])


@dataclass(frozen=True)
class WriteBody:
    params: str
    constants: list[str]
    mysql: list[str]
    mongo: list[str]
    mongo_imports: list[tuple[str, str]]
    timed_call: str
    timed_setup: str
    timed_teardown: str


def add_write(
    scaffold: Scaffold, *, name: str, signature: Signature, body: WriteBody | None = None
) -> None:
    declaration = signature.after("self")
    call = signature.call()
    helper = f"_{name}"

    contract = scaffold.file(WRITER_CONTRACT)
    contract.require_absent(rf"def {name}\(", f"write '{name}'")
    scaffold.import_types(WRITER_CONTRACT, signature)
    contract.append_to_class(["    @abstractmethod", f"    def {name}({declaration}) -> None: ..."])

    composed = scaffold.file(COMPOSED)
    scaffold.import_types(COMPOSED, signature)
    composed.insert_after_last(
        "self._writer.",
        [
            "    @override",
            f"    def {name}({declaration}) -> None:",
            f"        self._writer.{name}({call})",
        ],
    )

    for path, session, lines in (
        (MYSQL_WRITER, "connection: Connection", body.mysql if body else []),
        (MONGO_WRITER, "session: ClientSession", body.mongo if body else []),
    ):
        writer = scaffold.file(path)
        writer.require_absent(rf"def {helper}\(", f"helper '{helper}'")
        scaffold.import_types(path, signature)
        argument = session.split(":")[0]
        inner_call = f"{argument}, {call}" if call else argument
        writer.insert_before_private(
            [
                "    @override",
                f"    def {name}({declaration}) -> None:",
                f"        def operation({session}) -> None:",
                f"            self.{helper}({inner_call})",
                "",
                "        self._transaction(operation)",
                "",
                f"    def {helper}({signature.after(f'self, {session}')}) -> None:",
                *([f"        {line}" for line in lines] or ["        raise NotImplementedError"]),
            ]
        )

    add_test_entry(scaffold, "PROBES: list", name, signature)

    if body is not None:
        add_write_body(scaffold, name, body)
        return
    scaffold.todo += [
        f"{MYSQL_WRITER}: write {helper}(); lock the movie totals, then the user's, then the row",
        f"{MONGO_WRITER}: write {helper}(); pass session=session to every call",
        "both: every change to a rating also changes rating_count and rating_sum of movie and user",
        "then: make check",
    ]


def add_write_body(scaffold: Scaffold, name: str, body: WriteBody) -> None:
    queries = scaffold.file(MYSQL_QUERIES)
    queries.require_absent(rf"^    {name.upper()}:", f"query constant {name.upper()}")
    queries.insert_before_first_member(body.constants)
    for module, imported in body.mongo_imports:
        scaffold.file(MONGO_WRITER).import_name(module, imported, type_checking=False)
    steps = scaffold.file(TIMED_STEPS)
    numbers = [int(n) for line in steps.lines for n in re.findall(r'"W(\d+)"', line)]
    operation = f"W{max(numbers, default=0) + 1}"
    step = [
        "            TimedStepDto(",
        f'                "{operation}",',
        f"                lambda: {body.timed_call},",
    ]
    if body.timed_setup:
        step.append(f"                setup=lambda: {body.timed_setup},")
    if body.timed_teardown:
        step.append(f"                teardown=lambda: {body.timed_teardown},")
    steps.insert_before_last("        ]", [*step, "            ),"])
    scaffold.todo += [
        f"timed as {operation}: make time ARGS='--only {operation}' measures it in both databases",
        f"check it: make time ARGS='--only {operation} --runs 2 --warmup 0', then make verify",
    ]


def add_test_entry(scaffold: Scaffold, next_list: str, name: str, signature: Signature) -> None:
    positional, keywords = signature.test_arguments()
    scaffold.file(COMPOSITION_TEST).insert_before_closing(
        next_list, f"    ({name!r}, {positional!r}, {keywords!r}),"
    )


def dto_source(dto: str, fields: tuple[Parameter, ...]) -> str:
    body = "\n".join(f"    {field.name}: {field.annotation}" for field in fields)
    return (
        "from __future__ import annotations\n\n"
        "from dataclasses import dataclass\n\n\n"
        "@dataclass(frozen=True, slots=True)\n"
        f"class {dto}:\n{body}\n"
    )


def converted(value: str, annotation: str) -> str:
    base, _, optional = annotation.partition(" | ")
    if base not in {"float", "int", "bool"}:
        return value
    if optional == "None":
        return f"None if {value} is None else {base}({value})"
    return f"{base}({value})"


def format_files(root: Path, paths: list[Path]) -> None:
    files = [str(path) for path in paths if path.suffix == ".py"]
    for tool in (["check", "--fix", "--select", "I"], ["format"]):
        subprocess.run(["uv", "run", "ruff", *tool, *files], cwd=root, check=True)  # noqa: S603, S607 - ruff on the files this script wrote


def add_column(scaffold: Scaffold, *, name: str, kind: str, expression: str, edit: bool) -> None:
    sql_type, bson_type, pandas_type = COLUMN_TYPES[kind]
    column = f'        Column("{name}", {sql_type}),'
    field = f'            "{name}": {{"bsonType": "{bson_type}"}},'
    table = scaffold.file(MOVIES_TABLE)
    collection = scaffold.file(MOVIES_COLLECTION)
    if edit:
        table.replace_line(rf'^        Column\("{name}", ', column, f"column '{name}'")
        collection.replace_line(rf'^            "{name}": {{"bsonType"', field, f"field '{name}'")
        scaffold.todo += [
            f"{MOVIES_TRANSFORMER}: check that the values of {name} are of type {kind}",
            "then: make rebuild (it recreates both databases), make verify",
        ]
        return
    table.require_absent(rf'Column\("{name}"', f"column '{name}'")
    table.insert_before_line('        Column("rating_count", Integer, nullable=False),', [column])
    collection.insert_before_line(
        '            "rating_count": {"bsonType": "int", "minimum": 0},', [field]
    )
    value = f'({expression}).astype("{pandas_type}")' if expression else "None"
    add_csv_columns_to_fixture(scaffold, re.findall(r'source\["(\w+)"\]', expression))
    scaffold.file(MOVIES_TRANSFORMER).insert_before_line(
        '        return {**tables, "movies": movies}', [f'        movies["{name}"] = {value}', ""]
    )
    scaffold.file(MYSQL_VERIFY).insert_before_line(
        '                    " rating_sum, collection_id FROM movies WHERE movie_id = :movie"',
        [f'                    " {name},"'],
    )
    scaffold.file(MONGO_VERIFY).insert_before_line(
        '            "rating_count": doc["rating_count"],',
        [f'            "{name}": doc.get("{name}"),'],
    )
    if kind == "bigint":
        add_long(collection, name)
    if not expression:
        scaffold.todo.append(
            f'{MOVIES_TRANSFORMER}: give movies["{name}"] its values, from source or other columns'
        )
    scaffold.todo += [
        "then: make rebuild (it recreates both databases), make verify",
    ]


def add_csv_columns_to_fixture(scaffold: Scaffold, columns: list[str]) -> None:
    fixture = scaffold.file(ETL_TEST)
    for column in columns:
        if any(line.strip().startswith(f'"{column}":') for line in fixture.lines):
            continue
        fixture.insert_near(
            """"production_companies": ["[]", "[{'id': 3, 'name': 'Pixar'}]", "[]"],""",
            [f'"{column}": [None] * 3,'],
            after=True,
        )


def table_column_expression(column: str, kind: str) -> str:
    cell = f'source["{column}"]'
    if kind == "bool":
        return f'({cell} == "True").astype("boolean")'
    if kind in {"int", "bigint"}:
        return f'pd.to_numeric({cell}, errors="coerce").round().astype("Int64")'
    if kind == "float":
        return f'pd.to_numeric({cell}, errors="coerce")'
    return cell


def collection_source(name: str, class_name: str, columns: list[tuple[str, str]]) -> str:
    properties = "\n".join(
        f'            "{column}": {{"bsonType": {TABLE_TYPES[kind][1]}}},'
        for column, kind in columns
    )
    return f"""from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.framework.etl.steps.DriverRows import DriverRows

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet


class {class_name}:
    NAME: ClassVar[str] = "{name}"

    SCHEMA: ClassVar[dict[str, Any]] = {{
        "bsonType": "object",
        "additionalProperties": False,
        "required": ["_id"],
        "properties": {{
            "_id": {{"bsonType": "int"}},
{properties}
        }},
    }}

    @classmethod
    def plan(cls, tables: TableSet) -> TablePlanDto:
        return TablePlanDto(
            cls.NAME,
            [
                {{"_id": row["movie_id"], **row[cls.NAME]}}
                for row in DriverRows.of(tables["movies"])
                if row.get(cls.NAME)
            ],
        )
"""


def parse_table_columns(text: str) -> list[tuple[str, str]]:
    columns = []
    for item in split_top_level(text):
        name, _, kind = (part.strip() for part in item.partition(":"))
        if not valid_name(name) or kind not in TABLE_TYPES:
            msg = f"each column is 'name:type' with type in {sorted(TABLE_TYPES)}, got '{item}'"
            raise ScaffoldError(msg)
        columns.append((name, kind))
    if not columns:
        msg = "the table needs at least one column"
        raise ScaffoldError(msg)
    return columns


def add_table(scaffold: Scaffold, *, name: str, columns: list[tuple[str, str]], mongo: str) -> None:
    if not name.startswith("movie_"):
        msg = f"a table linked to the movies is named movie_..., got '{name}'"
        raise ScaffoldError(msg)
    tables = scaffold.file(MOVIES_TABLE)
    tables.require_absent(rf"^    {name}: ClassVar", f"table '{name}'")
    tables.insert_near(
        'movie_keywords: ClassVar[Table] = _link("movie_keywords", "keyword_id", "keywords")',
        [
            f"{name}: ClassVar[Table] = Table(",
            f'    "{name}",',
            "    MySQLConnection.metadata,",
            '    Column("movie_id", ForeignKey("movies.movie_id", ondelete="RESTRICT"), '
            "primary_key=True),",
            *(f'    Column("{column}", {TABLE_TYPES[kind][0]}),' for column, kind in columns),
            ")",
        ],
        after=True,
    )
    frame = f"{name}_values"
    scaffold.file(MOVIES_TRANSFORMER).insert_near(
        'return {**tables, "movies": movies}',
        [
            f"{frame} = pd.DataFrame(",
            "    {",
            *(f'        "{c}": {table_column_expression(c, k)},' for c, k in columns),
            "    }",
            ")",
            f'movies["{name}"] = pd.Series(',
            "    [",
            "        {key: None if pd.isna(value) else value for key, value in row.items()}",
            f'        for row in {frame}.to_dict("records")',
            "    ],",
            "    index=movies.index,",
            '    dtype="object",',
            ")",
            "",
        ],
    )
    add_csv_columns_to_fixture(scaffold, [column for column, _ in columns])
    rows = scaffold.file(MOVIE_ROWS)
    rows.insert_near('"keywords",', [f'"{name}",'])
    rows.insert_near(
        'TablePlanDto("movie_keywords", cls._links(rows, "keywords", "keyword_id")),',
        [
            "TablePlanDto(",
            f'    "{name}",',
            f'    [{{"movie_id": row["movie_id"], **row["{name}"]}} for row in rows'
            f' if row.get("{name}")],',
            "),",
        ],
        after=True,
    )
    scaffold.file(STORE_PROBE).insert_near('"movie_keywords",', [f'"{name}",'], after=True)
    add_table_to_verify(scaffold, name, columns, mongo)
    collection = scaffold.file(MOVIES_COLLECTION)
    if mongo == "embed":
        collection.insert_near(
            '"keywords": {"bsonType": "array"},', [f'"{name}": {{"bsonType": "object"}},']
        )
    else:
        class_name = f"{pascal(name)}Collection"
        scaffold.create(
            MONGO_COLLECTIONS_DIR / f"{class_name}.py", collection_source(name, class_name, columns)
        )
        collection.insert_near(
            'doc["_id"] = doc.pop("movie_id")', [f'doc.pop("{name}", None)'], after=True
        )
        plan = scaffold.file(MONGO_PLAN)
        plan.import_name(f"reldoc.catalog.mongo.{class_name}", class_name, type_checking=False)
        plan.insert_near("PeopleCollection,", [f"{class_name},"], after=True)
        plan.replace_line(
            r"^        return \[CreditsCollection\.plan\(tables\), "
            r"RatingsCollection\.plan\(tables\)",
            "        return [CreditsCollection.plan(tables), RatingsCollection.plan(tables), "
            f"{class_name}.plan(tables)]",
            "the dependent collections",
        )
    add_table_to_tests(scaffold, name, mongo)
    scaffold.todo += [
        "then: make rebuild (it recreates both databases), make verify",
        f"then: make new, Add a query, 'Show columns from several tables', tick movies and {name}",
    ]


def add_table_to_verify(
    scaffold: Scaffold, name: str, columns: list[tuple[str, str]], mongo: str
) -> None:
    names = ", ".join(f'"{column}"' for column, _ in columns)
    mysql = scaffold.file(MYSQL_VERIFY)
    mysql.insert_near(
        '"keywords": self._ids(connection, "SELECT keyword_id FROM movie_keywords", movie),',
        [f'"{name}": self._one_row(connection, "{name}", ({names},), movie),'],
    )
    if not any("def _one_row(" in line for line in mysql.lines):
        mysql.append_to_class(
            [
                "    @staticmethod",
                "    def _one_row(",
                "        connection: Connection, table: str, columns: tuple[str, ...], movie: int",
                "    ) -> dict[str, Any] | None:",
                '        listed = ", ".join(columns)',
                '        select = f"SELECT {listed} FROM {table} WHERE movie_id = :movie"'
                "  # noqa: S608 - names from the code",
                '        found = connection.execute(text(select), {"movie": movie})',
                "        row = found.mappings().first()",
                "        return None if row is None else dict(row)",
            ]
        )
    found = (
        f'doc.get("{name}")'
        if mongo == "embed"
        else f'self._database["{name}"].find_one({{"_id": movie}}, {{"_id": 0}})'
    )
    scaffold.file(MONGO_VERIFY).insert_near(
        '"keywords": sorted(item["id"] for item in doc["keywords"]),', [f'"{name}": {found},']
    )


def add_table_to_tests(scaffold: Scaffold, name: str, mongo: str) -> None:
    catalog = scaffold.file(CATALOG_TABLES_TEST)
    catalog.insert_after_each('"movie_keywords",', f'"{name}",')
    catalog.insert_in_list('"movie_companies", "movie_keywords"', '"movie_keywords"', f'"{name}"')
    scaffold.file(SCHEMA_TEST).insert_after_each('"movie_keywords",', f'"{name}",')
    equivalence = scaffold.file(EQUIVALENCE_TEST)
    if mongo == "embed":
        equivalence.insert_near('"movie_keywords": 2,', [f'"{name}": 2,'], after=True)
        return
    equivalence.insert_after_each('"credits": "credits",', f'"{name}": "{name}",')
    equivalence.insert_near('"crew_credits": "credits",', [f'"{name}": "{name}",'], after=True)
    mongo_test = scaffold.file(MONGO_TEST)
    for marker, item in (
        ('COLLECTIONS = {"movies", "users", "ratings", "credits", "people"', f'"{name}"'),
        ('{"credits", "ratings"', f'"{name}"'),
        ('"credits": 2, "ratings": 2', f'"{name}": 0'),
    ):
        mongo_test.extend_braces(marker, item)


def add_list_to_tests(scaffold: Scaffold, name: str, link: str) -> None:
    for path in (CATALOG_TABLES_TEST, SCHEMA_TEST):
        test = scaffold.file(path)
        test.insert_after_each('"keywords",', f'"{name}",')
        test.insert_after_each('"movie_keywords",', f'"{link}",')
    catalog = scaffold.file(CATALOG_TABLES_TEST)
    catalog.append_to_list('"companies", "keywords"', f'"{name}"')
    catalog.append_to_list('"movie_companies", "movie_keywords"', f'"{link}"')
    equivalence = scaffold.file(EQUIVALENCE_TEST)
    equivalence.insert_near('"keywords": 0,', [f'"{name}": 0,'], after=True)
    equivalence.insert_near('"movie_keywords": 2,', [f'"{link}": 2,'], after=True)
    for path in MOVIE_FIXTURES:
        fixture = scaffold.file(path)
        line = next(line for line in fixture.lines if line.strip().startswith('"companies":'))
        movies = len(ast.literal_eval(line.strip().removeprefix('"companies":').rstrip(",")))
        fixture.insert_near(line.strip(), [f'"{name}": {[[] for _ in range(movies)]},'], after=True)


def add_long(collection: SourceFile, name: str) -> None:
    pattern = re.compile(r"^        for key in \((.*)\):$")
    keys = next((pattern.match(line) for line in collection.lines if pattern.match(line)), None)
    if keys is None:
        msg = f"the Int64 conversion was not found in {collection.path}"
        raise ScaffoldError(msg)
    names = [*re.findall(r'"(\w+)"', keys.group(1)), name]
    line = "        for key in (" + ", ".join(f'"{key}"' for key in names) + "):"
    collection.replace_line(pattern.pattern, line, "Int64 keys")


def add_list(scaffold: Scaffold, *, name: str, source: str, key: str, id_column: str) -> None:
    link = f"movie_{name}"
    tables = scaffold.file(MOVIES_TABLE)
    tables.require_absent(rf"^    {name}: ClassVar", f"table '{name}'")
    tables.insert_near(
        'keywords: ClassVar[Table] = _dictionary("keywords", "keyword_id", 255)',
        [
            f"{name}: ClassVar[Table] = Table(",
            f'    "{name}",',
            "    MySQLConnection.metadata,",
            f'    Column("{id_column}", String(16), primary_key=True),',
            '    Column("name", String(255), nullable=False),',
            ")",
        ],
        after=True,
    )
    tables.insert_near(
        'movie_keywords: ClassVar[Table] = _link("movie_keywords", "keyword_id", "keywords")',
        [f'{link}: ClassVar[Table] = _link("{link}", "{id_column}", "{name}")'],
        after=True,
    )

    parser = scaffold.file(CELL_PARSER)
    if not any("def coded(" in line for line in parser.lines):
        parser.insert_near(
            "def collection(value: Any) -> dict[str, Any] | None:  # noqa: ANN401 - CSV cell",
            [
                "def coded(value: Any, key: str) -> list[dict[str, Any]]:"
                "  # noqa: ANN401 - CSV cell",
                "    if not isinstance(value, str):",
                "        return []",
                "",
                '    unique = {item[key]: item["name"] for item in ast.literal_eval(value)}',
                "",
                '    return [{"id": code, "name": label} for code, label in unique.items()]',
                "",
                "@staticmethod",
            ],
        )
    scaffold.file(MOVIES_TRANSFORMER).insert_near(
        '"keywords": source["keywords"].map(TmdbCellParser.pairs),',
        [
            f'"{name}": source["{source}"].map(',
            f'    lambda cell: TmdbCellParser.coded(cell, "{key}")',
            "),",
        ],
    )

    rows = scaffold.file(MOVIE_ROWS)
    rows.insert_near('"keywords",', [f'"{name}",'])
    dictionary = f'cls._unique(cls._flat(rows, "{name}"), "{id_column}")'
    rows.insert_near(
        'TablePlanDto("keywords", cls._unique(cls._flat(rows, "keywords"), "keyword_id")),',
        [f'TablePlanDto("{name}", {dictionary}),'],
        after=True,
    )
    rows.insert_near(
        'TablePlanDto("movie_keywords", cls._links(rows, "keywords", "keyword_id")),',
        [f'TablePlanDto("{link}", cls._links(rows, "{name}", "{id_column}")),'],
        after=True,
    )

    scaffold.file(MOVIES_COLLECTION).insert_near(
        '"keywords": {"bsonType": "array"},', [f'"{name}": {{"bsonType": "array"}},']
    )
    scaffold.file(STORE_PROBE).insert_near('"movie_keywords",', [f'"{link}",'])
    select = " ".join(["SELECT", id_column, "FROM", link])
    scaffold.file(MYSQL_VERIFY).insert_near(
        '"keywords": self._ids(connection, "SELECT keyword_id FROM movie_keywords", movie),',
        [f'"{name}": self._ids(connection, "{select}", movie),'],
    )
    scaffold.file(MONGO_VERIFY).insert_near(
        '"keywords": sorted(item["id"] for item in doc["keywords"]),',
        [f'"{name}": sorted(item["id"] for item in doc.get("{name}", [])),'],
    )
    add_list_to_tests(scaffold, name, link)
    fixture = scaffold.file(ETL_TEST)
    if not any(line.strip().startswith(f'"{source}":') for line in fixture.lines):
        fixture.insert_near(
            """"production_companies": ["[]", "[{'id': 3, 'name': 'Pixar'}]", "[]"],""",
            [f'"{source}": ["[]"] * 3,'],
            after=True,
        )
    scaffold.todo += [
        "then: make rebuild (it recreates both databases), make verify",
    ]


@dataclass(frozen=True)
class Code:
    source: str


def py(value: object) -> str:
    if isinstance(value, Code):
        return value.source
    if isinstance(value, dict):
        return "{" + ", ".join(f"{py(key)}: {py(item)}" for key, item in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(py(item) for item in value) + "]"
    if isinstance(value, str):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return repr(value)


@dataclass(frozen=True)
class GroupKey:
    sql: str
    mongo: object
    annotation: str
    present: str = ""
    genres: bool = False


@dataclass(frozen=True)
class Condition:
    annotation: str
    sql: str
    mongo: dict[str, object]
    planned: str
    genres: bool = False


@dataclass(frozen=True)
class Source:
    table: str
    alias: str
    keys: dict[str, GroupKey]
    values: dict[str, str]
    conditions: dict[str, Condition]


def year_range(field: str, year: str) -> dict[str, object]:
    start = Code(f"datetime({year}, 1, 1, tzinfo=UTC)")
    end = Code(f"datetime({year} + 1, 1, 1, tzinfo=UTC)")
    return {field: {"$gte": start, "$lt": end}}


SOURCES = {
    "movies": Source(
        "movies",
        "m",
        {
            "language": GroupKey(
                "m.original_language", "$original_language", "str", present="original_language"
            ),
            "year": GroupKey(
                "YEAR(m.release_date)", {"$year": "$release_date"}, "int", present="release_date"
            ),
            "genre": GroupKey("g.name", "$genres.name", "str", genres=True),
        },
        {
            "rating_count": "int",
            "rating_sum": "float",
            "runtime": "int",
            "budget": "int",
            "revenue": "int",
            "tmdb_vote_average": "float",
            "tmdb_vote_count": "int",
            "tmdb_popularity": "float",
        },
        {
            "genre": Condition(
                "str", "g.name = :genre", {"genres.name": Code("genre")}, "cls.GENRE", genres=True
            ),
            "year": Condition(
                "int",
                "YEAR(m.release_date) = :year",
                year_range("release_date", "year"),
                "cls.YEAR",
            ),
            "language": Condition(
                "str",
                "m.original_language = :language",
                {"original_language": Code("language")},
                '"en"',
            ),
            "min_ratings": Condition(
                "int",
                "m.rating_count >= :min_ratings",
                {"rating_count": {"$gte": Code("min_ratings")}},
                "cls.MIN_RATINGS",
            ),
        },
    ),
    "ratings": Source(
        "ratings",
        "r",
        {
            "year": GroupKey("YEAR(r.rated_at)", {"$year": "$rated_at"}, "int"),
            "rating": GroupKey("r.rating", "$rating", "float"),
            "user_id": GroupKey("r.user_id", "$_id.user_id", "int"),
            "movie_id": GroupKey("r.movie_id", "$_id.movie_id", "int"),
        },
        {"rating": "float"},
        {
            "user_id": Condition(
                "UserId", "r.user_id = :user_id", {"_id.user_id": Code("user_id")}, "inputs.user_id"
            ),
            "movie_id": Condition(
                "MovieId",
                "r.movie_id = :movie_id",
                {"_id.movie_id": Code("movie_id")},
                "inputs.movie_id",
            ),
            "year": Condition(
                "int", "YEAR(r.rated_at) = :year", year_range("rated_at", "year"), "cls.YEAR"
            ),
        },
    ),
}
AGGREGATES = ("count", "sum", "avg", "min", "max", "ratio")
GENRE_JOINS = (
    "JOIN movie_genres mg ON mg.movie_id = m.movie_id",
    "JOIN genres g ON g.genre_id = mg.genre_id",
)


@dataclass(frozen=True)
class Measure:
    name: str
    annotation: str
    sql: str
    accumulators: dict[str, object]
    projection: object


class Aggregation:
    def __init__(  # noqa: PLR0913 - one value per command-line option
        self, source: str, key: str, *, measures: str, conditions: str, order: str, limit: str
    ) -> None:
        if source not in SOURCES:
            msg = f"--from must be one of {sorted(SOURCES)}, got '{source}'"
            raise ScaffoldError(msg)
        self.source = SOURCES[source]
        self.collection = source
        self.key_name = key
        self.key = self._pick(self.source.keys, key, "--group")
        self.measures = [self._measure(item) for item in split_top_level(measures)]
        if not self.measures:
            msg = "--agg needs at least one measure, e.g. total=count"
            raise ScaffoldError(msg)
        names = [part for part in split_top_level(conditions) if part]
        self.conditions = {
            name: self._pick(self.source.conditions, name, "--filter") for name in names
        }
        self.order, self.descending = self._order(order)
        self.limit = limit

    @staticmethod
    def _pick[T](options: dict[str, T], name: str, option: str) -> T:
        if name not in options:
            msg = f"{option} '{name}' is not one of {sorted(options)}"
            raise ScaffoldError(msg)
        return options[name]

    def _measure(self, item: str) -> Measure:
        name, _, spec = (part.strip() for part in item.partition("="))
        kind, _, field = spec.partition(":")
        if not valid_name(name) or kind not in AGGREGATES:
            msg = f"each --agg is 'name=kind[:field]' with kind in {AGGREGATES}, got '{item}'"
            raise ScaffoldError(msg)
        if kind == "count":
            return Measure(name, "int", "COUNT(*)", {name: {"$sum": 1}}, 1)
        if kind == "ratio":
            top, _, bottom = field.partition("/")
            return self._divided(name, self._value(top), f"SUM({self._column(bottom)})", bottom)
        annotation = self._pick(self.source.values, field, f"--agg {kind}")
        column = self._column(field)
        if kind == "sum":
            return Measure(
                name, annotation, f"COALESCE(SUM({column}), 0)", {name: {"$sum": f"${field}"}}, 1
            )
        if kind == "avg":
            return self._divided(name, field, f"COUNT({column})", None)
        accumulator = f"${kind}"
        return Measure(
            name,
            f"{annotation} | None",
            f"{kind.upper()}({column})",
            {name: {accumulator: f"${field}"}},
            1,
        )

    def _value(self, field: str) -> str:
        self._pick(self.source.values, field, "--agg ratio")
        return field

    def _column(self, field: str) -> str:
        self._value(field)
        return f"{self.source.alias}.{field}"

    def _divided(self, name: str, top: str, bottom_sql: str, bottom: str | None) -> Measure:
        top_sum, bottom_sum = f"{name}_top", f"{name}_bottom"
        counted = (
            {"$sum": f"${bottom}"}
            if bottom
            else {"$sum": {"$cond": [{"$gt": [f"${top}", None]}, 1, 0]}}
        )
        sql = f"CAST(SUM({self._column(top)}) AS DOUBLE) / NULLIF({bottom_sql}, 0)"
        projection = {
            "$cond": [
                {"$gt": [f"${bottom_sum}", 0]},
                {"$divide": [f"${top_sum}", f"${bottom_sum}"]},
                None,
            ]
        }
        return Measure(
            name,
            "float | None",
            sql,
            {top_sum: {"$sum": f"${top}"}, bottom_sum: counted},
            projection,
        )

    def _order(self, order: str) -> tuple[str, bool]:
        name, _, direction = order.strip().partition(" ")
        name = name or self.measures[0].name
        direction = direction.strip().lower() or "desc"
        if name not in {self.key_name, *(m.name for m in self.measures)} or direction not in {
            "asc",
            "desc",
        }:
            msg = f"--order is 'field asc|desc' on the key or a measure, got '{order}'"
            raise ScaffoldError(msg)
        return name, direction == "desc"

    def fields(self) -> tuple[Parameter, ...]:
        key = Parameter(self.key_name, self.key.annotation, keyword_only=False)
        measures = (Parameter(m.name, m.annotation, keyword_only=False) for m in self.measures)
        return (key, *measures)

    def signature(self) -> Signature:
        parameters = [
            Parameter(name, condition.annotation, keyword_only=False)
            for name, condition in self.conditions.items()
        ]
        if self.limit == "limit":
            parameters.append(Parameter("limit", "int", keyword_only=True))
        return Signature(tuple(parameters))

    def planned(self) -> str:
        values = [condition.planned for condition in self.conditions.values()]
        if self.limit == "limit":
            values.append("limit=cls.LIMIT")
        return ", ".join(values)

    def _genres(self) -> bool:
        return self.key.genres or any(c.genres for c in self.conditions.values())

    def sql(self) -> tuple[str, ...]:
        alias = self.source.alias
        selected = [f"{self.key.sql} AS {self.key_name}"]
        selected += [f"{m.sql} AS {m.name}" for m in self.measures]
        lines = [f"SELECT {selected[0]}"]
        for item in selected[1:]:
            top, divided, bottom = item.partition(" / ")
            lines += [f", {top}", f" / {bottom}"] if divided else [f", {item}"]
        lines.append(f" FROM {self.source.table} {alias}")
        if self._genres():
            lines += [f" {join}" for join in GENRE_JOINS]
        lines.append(f" WHERE {self.key.sql} IS NOT NULL")
        lines += [f" AND {condition.sql}" for condition in self.conditions.values()]
        lines.append(f" GROUP BY {self.key.sql}")
        direction = "DESC" if self.descending else "ASC"
        tie = f", {self.key_name}" if self.order != self.key_name else ""
        lines.append(f" ORDER BY {self.order} {direction}{tie}")
        if self.limit:
            lines.append(f" LIMIT {':limit' if self.limit == 'limit' else int(self.limit)}")
        return tuple(lines)

    def pipeline(self) -> str:
        first: dict[str, object] = {}
        if self.key.present:
            first[self.key.present] = {"$ne": None}
        for condition in self.conditions.values():
            first.update(condition.mongo)
        stages: list[object] = [{"$match": first}] if first else []
        if self.key.genres:
            stages.append({"$unwind": "$genres"})
            genre = self.conditions.get("genre")
            if genre:
                stages.append({"$match": genre.mongo})
        group: dict[str, object] = {"_id": self.key.mongo}
        for measure in self.measures:
            group.update(measure.accumulators)
        stages.append({"$group": group})
        projection: dict[str, object] = {"_id": 0, self.key_name: "$_id"}
        projection.update({m.name: m.projection for m in self.measures})
        stages.append({"$project": projection})
        order: dict[str, object] = {self.order: -1 if self.descending else 1}
        if self.order != self.key_name:
            order[self.key_name] = 1
        stages.append({"$sort": order})
        if self.limit:
            stages.append({"$limit": Code("limit") if self.limit == "limit" else int(self.limit)})
        return py(stages)


class TopMovies:
    AVERAGE: ClassVar[str] = "average_rating"

    def __init__(self, field: str, *, conditions: str, order: str, limit: str) -> None:
        self.source = SOURCES["movies"]
        self.collection = "movies"
        if field != self.AVERAGE and field not in self.source.values:
            fields = sorted([*self.source.values, self.AVERAGE])
            msg = f"--top '{field}' is not one of {fields}"
            raise ScaffoldError(msg)
        self.field = field
        names = [part for part in split_top_level(conditions) if part]
        self.conditions = {
            name: Aggregation._pick(self.source.conditions, name, "--filter") for name in names
        }
        direction = order.strip().lower() or "desc"
        if direction not in {"asc", "desc"}:
            msg = f"--order is asc or desc for --top, got '{order}'"
            raise ScaffoldError(msg)
        self.descending = direction == "desc"
        self.limit = limit

    def _annotation(self) -> str:
        if self.field == self.AVERAGE:
            return "float"
        return self.source.values[self.field]

    def fields(self) -> tuple[Parameter, ...]:
        return (
            Parameter("movie_id", "int", keyword_only=False),
            Parameter("title", "str", keyword_only=False),
            Parameter(self.field, self._annotation(), keyword_only=False),
        )

    def signature(self) -> Signature:
        parameters = [
            Parameter(name, condition.annotation, keyword_only=False)
            for name, condition in self.conditions.items()
        ]
        if self.limit == "limit":
            parameters.append(Parameter("limit", "int", keyword_only=True))
        return Signature(tuple(parameters))

    def planned(self) -> str:
        values = [condition.planned for condition in self.conditions.values()]
        if self.limit == "limit":
            values.append("limit=cls.LIMIT")
        return ", ".join(values)

    def sql(self) -> tuple[str, ...]:
        if self.field == self.AVERAGE:
            value = "CAST(m.rating_sum AS DOUBLE) / NULLIF(m.rating_count, 0)"
            present = "m.rating_count > 0"
        else:
            value = f"m.{self.field}"
            present = f"m.{self.field} IS NOT NULL"
        lines = [
            "SELECT m.movie_id AS movie_id, m.title AS title",
            f", {value} AS {self.field}",
            " FROM movies m",
        ]
        if any(c.genres for c in self.conditions.values()):
            lines += [f" {join}" for join in GENRE_JOINS]
        lines.append(f" WHERE {present}")
        lines += [f" AND {condition.sql}" for condition in self.conditions.values()]
        direction = "DESC" if self.descending else "ASC"
        lines.append(f" ORDER BY {self.field} {direction}, movie_id")
        if self.limit:
            lines.append(f" LIMIT {':limit' if self.limit == 'limit' else int(self.limit)}")
        return tuple(lines)

    def pipeline(self) -> str:
        first: dict[str, object]
        if self.field == self.AVERAGE:
            first = {"rating_count": {"$gt": 0}}
            value: object = {"$divide": ["$rating_sum", "$rating_count"]}
        else:
            first = {self.field: {"$ne": None}}
            value = f"${self.field}"
        for condition in self.conditions.values():
            first.update(condition.mongo)
        stages: list[object] = [
            {"$match": first},
            {"$project": {"_id": 0, "movie_id": "$_id", "title": 1, self.field: value}},
            {"$sort": {self.field: -1 if self.descending else 1, "movie_id": 1}},
        ]
        if self.limit:
            stages.append({"$limit": Code("limit") if self.limit == "limit" else int(self.limit)})
        return py(stages)


UNDO = Path(".scaffold/undo")
UNDO_MANIFEST = "manifest.json"
SCHEMA_FILES = (Path("schemas/sql/schema.sql"), Path("schemas/mongo/collections.js"))


def keep_for_undo(root: Path, changed: list[Path], created: list[Path], *, more: bool) -> None:
    folder = root / UNDO
    manifest = folder / UNDO_MANIFEST
    if not more and folder.exists():
        shutil.rmtree(folder)
    saved = (
        json.loads(manifest.read_text(encoding="utf-8"))
        if manifest.exists()
        else {"changed": [], "created": []}
    )
    for path in changed:
        if str(path) in saved["changed"] or str(path) in saved["created"]:
            continue
        copy = folder / path
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / path, copy)
        saved["changed"].append(str(path))
    saved["created"] += [str(path) for path in created if str(path) not in saved["created"]]
    folder.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(saved, indent=2), encoding="utf-8")


def undo(root: Path) -> int:
    folder = root / UNDO
    manifest = folder / UNDO_MANIFEST
    if not manifest.exists():
        print("nothing to undo")
        return 1
    saved = json.loads(manifest.read_text(encoding="utf-8"))
    for name in saved["changed"]:
        shutil.copy2(folder / name, root / name)
        print(f"  restored {name}")
    for name in saved["created"]:
        (root / name).unlink(missing_ok=True)
        print(f"  deleted  {name}")
    shutil.rmtree(folder)
    print("undone: the files are as they were before the last make new")
    return 0


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Adds the skeleton of a new read or write")
    parser.add_argument("--root", type=Path, default=Path())
    parser.add_argument("--dry-run", action="store_true", help="only list the files")
    parser.add_argument("--no-format", action="store_true", help="skip ruff on the changed files")
    kinds = parser.add_subparsers(dest="kind", required=True)
    parser.add_argument("--more", action="store_true", help="add to the last undo, not replace")
    kinds.add_parser("undo", help="puts back the files the last generation changed")

    read = kinds.add_parser("read", help="a new read in both databases, timed and compared")
    read.add_argument("operation", help="its name in the reports, e.g. R11")
    read.add_argument("name", help="the method, e.g. ratings_per_language")
    read.add_argument("--fields", default="", help='e.g. "language: str, total: int"')
    read.add_argument("--params", default="", help='e.g. "genre: str, *, limit: int"')
    read.add_argument(
        "--planned",
        default="",
        help='the call in PlannedOperations, e.g. "cls.GENRE, limit=cls.LIMIT"',
    )
    read.add_argument("--dto", default="", help="the result class; by default from the name")
    read.add_argument("--collection", choices=COLLECTIONS, default="movies")
    query = read.add_argument_group("a grouped query, written for both databases")
    query.add_argument("--from", dest="source", default="movies", choices=sorted(SOURCES))
    query.add_argument("--group", default="", help="the key, e.g. language, year, genre")
    query.add_argument(
        "--agg", default="", help='e.g. "movies=count, avg=ratio:rating_sum/rating_count"'
    )
    query.add_argument("--filter", default="", help='equality filters, e.g. "genre, min_ratings"')
    query.add_argument("--order", default="", help='e.g. "total desc"; ties go by the key')
    query.add_argument("--limit", default="", help="a number, or 'limit' for a parameter")
    query.add_argument("--top", default="", help="the movies with the highest value of a field")
    query.add_argument(
        "--select", default="", help='columns of joined tables: "movies.title, users.user_id"'
    )
    query.add_argument(
        "--where", default="", help="equality filters on table.column, each a parameter"
    )
    query.add_argument("--measures", default="", help='with --select: "total=count, avg_x=avg:t.x"')

    column = kinds.add_parser("column", help="a new movie column in both databases")
    column.add_argument("name", help="the column, e.g. profit")
    column.add_argument("--type", dest="kind_type", choices=sorted(COLUMN_TYPES), required=True)
    column.add_argument(
        "--expr", default="", help='pandas, e.g. \'movies["revenue"] - movies["budget"]\''
    )
    column.add_argument("--edit", action="store_true", help="change the type of an existing column")

    table = kinds.add_parser("table", help="a new table of movie values taken from the CSV")
    table.add_argument("name", help="the table, e.g. movie_details")
    table.add_argument(
        "--columns", required=True, help='CSV columns, e.g. "video:bool, homepage:str"'
    )
    table.add_argument("--mongo", choices=["embed", "collection"], default="embed")

    listed = kinds.add_parser("list", help="a TMDB list of a movie: a table, a link and an array")
    listed.add_argument("name", help=f"one of {sorted(LISTS)}, or any name with the options below")
    listed.add_argument("--source", default="", help="the CSV column, e.g. production_countries")
    listed.add_argument("--key", default="", help="the code inside each item, e.g. iso_3166_1")
    listed.add_argument(
        "--id", dest="id_column", default="", help="the key column, e.g. country_id"
    )

    write = kinds.add_parser("write", help="a new write in both databases, in a transaction")
    write.add_argument("name", help="the method, e.g. change_rating")
    write.add_argument("--params", default="", help='e.g. "user_id: UserId, movie_id: MovieId"')
    write.add_argument(
        "--template",
        default="",
        choices=["", "movie_field", "move_user", "rename_genre"],
        help="a ready write: its SQL, its MongoDB update and its timing are written too",
    )
    write.add_argument("--field", default="", help="with --template movie_field: the column")
    return parser.parse_args(argv)


def build(arguments: argparse.Namespace) -> Scaffold:
    if not valid_name(arguments.name):
        msg = f"the name must be snake_case and not a Python word, got '{arguments.name}'"
        raise ScaffoldError(msg)
    scaffold = Scaffold(arguments.root)
    if arguments.kind == "table":
        add_table(
            scaffold,
            name=arguments.name,
            columns=parse_table_columns(arguments.columns),
            mongo=arguments.mongo,
        )
        return scaffold
    if arguments.kind == "list":
        source, key, id_column = LISTS.get(arguments.name, ("", "", ""))
        source = arguments.source or source
        key = arguments.key or key
        id_column = arguments.id_column or id_column
        if not (source and key and id_column):
            msg = f"'{arguments.name}' is not one of {sorted(LISTS)}: give --source, --key and --id"
            raise ScaffoldError(msg)
        add_list(scaffold, name=arguments.name, source=source, key=key, id_column=id_column)
        return scaffold
    if arguments.kind == "column":
        add_column(
            scaffold,
            name=arguments.name,
            kind=arguments.kind_type,
            expression=arguments.expr,
            edit=arguments.edit,
        )
        return scaffold
    signature = Signature.parse(arguments.params)
    if arguments.kind == "write":
        body = None
        if arguments.template:
            import scaffold_writes  # noqa: PLC0415 - it needs the project's schema, only here

            body = scaffold_writes.body(arguments.template, arguments.name, arguments.field)
            signature = Signature.parse(body.params)
        add_write(scaffold, name=arguments.name, signature=signature, body=body)
        return scaffold
    if not OPERATION.match(arguments.operation):
        msg = f"the operation must look like R11, got '{arguments.operation}'"
        raise ScaffoldError(msg)
    dto = arguments.dto or f"{pascal(arguments.name)}Dto"
    if not CLASS_NAME.match(dto):
        msg = f"the result class must be PascalCase and end in Dto, got '{dto}'"
        raise ScaffoldError(msg)
    if arguments.group or arguments.top or arguments.select:
        add_read(scaffold, grouped_read(arguments, dto))
        return scaffold
    if signature.parameters and not arguments.planned:
        msg = "a read with parameters needs --planned, the arguments PlannedOperations passes"
        raise ScaffoldError(msg)
    read = Read(
        arguments.operation,
        arguments.name,
        dto,
        parse_fields(arguments.fields),
        signature,
        arguments.planned,
        arguments.collection,
    )
    add_read(scaffold, read)
    return scaffold


def grouped_read(arguments: argparse.Namespace, dto: str) -> Read:
    if arguments.fields or arguments.params or (arguments.planned and not arguments.select):
        msg = "--group writes the fields, parameters and planned call itself; leave those out"
        raise ScaffoldError(msg)
    if arguments.limit not in {"", "limit"} and not arguments.limit.isdigit():
        msg = f"--limit is a number or 'limit', got '{arguments.limit}'"
        raise ScaffoldError(msg)
    query: Aggregation | TopMovies | Any
    if arguments.select:
        import scaffold_joins  # noqa: PLC0415 - it needs the project's schema, only here

        query = scaffold_joins.JoinSelect(
            arguments.select,
            where=arguments.where,
            planned=arguments.planned,
            order=arguments.order,
            limit=arguments.limit,
            measures=arguments.measures,
        )
    elif arguments.top:
        query = TopMovies(
            arguments.top, conditions=arguments.filter, order=arguments.order, limit=arguments.limit
        )
    else:
        query = Aggregation(
            arguments.source,
            arguments.group,
            measures=arguments.agg,
            conditions=arguments.filter,
            order=arguments.order,
            limit=arguments.limit,
        )
    return Read(
        arguments.operation,
        arguments.name,
        dto,
        query.fields(),
        query.signature(),
        query.planned(),
        query.collection,
        query.sql(),
        query.pipeline(),
    )


def main(argv: list[str] | None = None) -> int:
    arguments = parse_arguments(argv)
    if arguments.kind == "undo":
        return undo(arguments.root)
    try:
        scaffold = build(arguments)
    except ScaffoldError as error:
        print(f"nothing changed: {error}", file=sys.stderr)
        return 1
    changed = scaffold.changed()
    if not arguments.dry_run:
        backed = [*scaffold.changed_files()]
        if arguments.kind in {"column", "list", "table"}:
            backed += [path for path in SCHEMA_FILES if (arguments.root / path).exists()]
        keep_for_undo(arguments.root, backed, scaffold.created_files(), more=arguments.more)
        scaffold.save()
        if not arguments.no_format:
            format_files(arguments.root, changed)
    print("these files will change:" if arguments.dry_run else "these files changed:")
    for path in changed:
        print(f"  {path}")
    print("what is left:")
    for step in scaffold.todo:
        print(f"  {step}")
    return 0


if __name__ == "__main__":
    sys.modules.setdefault("scaffold", sys.modules["__main__"])
    sys.exit(main())
