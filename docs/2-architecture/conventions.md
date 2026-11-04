# Conventions

The code reads like Java or C#: one class per file, interfaces and bases named for what they
are, data carriers marked as such. Most of these rules are not just agreed, they are tested:
[`tests/unit/architecture/test_naming.py`](../../tests/unit/architecture/test_naming.py) and
[`test_documentation.py`](../../tests/unit/architecture/test_documentation.py) fail
`make check` when one is broken, and list every violation at once.

## Naming (tested)

| Rule | Example |
|---|---|
| One class per file, named like the file. A file may instead hold only `type` aliases or `NewType`s. | `MySQLLoader.py` holds `MySQLLoader`; `Ids.py` holds `UserId`, `MovieId`... |
| An ABC with only abstract methods is an interface: `I` + name. | `ILoader`, `IMovieStore` |
| An ABC that carries code is a base: name + `Base`. | `BatchLoaderBase`, `CommandBase` |
| A class that implements a role ends with that role. | `ILoader` → `MongoLoader`; `CommandBase` → `TimeCommand`; `IMeasurement` → `QueryTimingMeasurement` |
| A dataclass with no behaviour is a DTO and ends with `Dto`. | `LoadRecordDto`, `AnswerDto` |

The list of roles and their suffixes is `ROLES` in `test_naming.py`; a new base or interface
gets a line there.

Two kinds of data carrier do not end with `Dto`:
- **Commands and queries** of the workload end with `Command` or `Query`
  (`RateMovieCommand`, `MovieSearchQuery`): they read as the operation they ask for.
- **Value objects** read everywhere by their name: `Rating`, `GeoPoint` and `Settings`
  (`VALUE_OBJECTS` in the test). `Rating(4.0)` says more than `RatingDto(4.0)`.

A DTO may reshape its own data (properties, `record()`, a check in `__post_init__`, named
constructors) but never acts on anything else.

## Folders by kind (tested)

Supporting types live in a folder named after their kind:

| Kind | Folder |
|---|---|
| interfaces | `contracts/` |
| abstract bases | `abstracts/` |
| DTOs | `dtos/` (the workload's query results: `results/`) |
| enums | `enums/` |

So `ingestion/verify/` holds the classes that do the work, with `contracts/IVerifyReader.py`
and `dtos/VerifyReportDto.py` beside them. A package that holds only one kind is already that
folder (e.g. `ingestion/batch/` holds only `BatchLoaderBase`).

**Why:** opening a package shows its working classes first; the types that only describe them
are one level down, always in the same place.

## Documentation (tested)

- Every package has an `__init__.py` whose docstring says **What** it holds and **Why** it exists.
- Every class a docstring names in backticks must still exist, so a rename without updating
  the docs fails the test.

## Style (agreed, not tested)

- **No comments inside classes**, except for a point the code cannot say itself (a database quirk,
  a measured trade-off). The *why* goes in the package docstring.
- Constants as `ClassVar`s on the class that uses them, not module globals.
- `from __future__ import annotations` everywhere; imports needed only for types go under
  `TYPE_CHECKING`.
- Errors of the domain are the project's own (`NotFoundError`, `InvalidValueError`...), mapped
  the same way from both databases.

## Tooling

`make check` runs, in order:

1. `ruff format --check` and `ruff check`: a wide rule set (pyflakes, bugbear, security,
   annotations, pylint, ...) at 100 columns; config in [`pyproject.toml`](../../pyproject.toml).
2. `mypy --strict` on Python 3.13.
3. `lint-imports`: the [import rules](import-rules.md).
4. `pytest -m "not integration"`: unit tests, including the architecture tests above.

`make test-integration` runs the tests marked `integration` inside the `bench` container,
against the real databases. `make format` fixes what ruff can.
