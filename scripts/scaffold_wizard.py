# AI-GENERATED. Built after the project, only to try schema changes, queries and writes
# quickly while mirroring the project's own patterns. The project itself never used it:
# it is an extra that makes the repository feel like the scaffolding of Laravel and other
# frameworks (make new, make map, make new-undo).

# ruff: noqa: T201 - an interactive command-line tool: it prints

from __future__ import annotations

import ast
import csv
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Protocol

import scaffold
import scaffold_joins
import scaffold_writes
import schema_map

if TYPE_CHECKING:
    from collections.abc import Callable

type Check = Callable[[str], None]
type Choices = list[tuple[str, str]]

MOVIES_CSV = Path("data/raw/movies_metadata.csv")
RESULTS = Path("data/results")
CSV_SAMPLE = 5000
TEXT_LIMIT = 255
INT_LIMIT = 2**31 - 1
EXAMPLE_WIDTH = 40

MENU: Choices = [
    ("read", "Add a query (a question to the data, like R1 to R10)"),
    ("write", "Add a change to the data (like W1 to W5): you write what it changes"),
    ("csv", "Add movie columns taken from the CSV (also countries and languages)"),
    ("table", "Add a new table from the CSV, linked to the movies (one row per movie)"),
    ("map", "See the tables, how they connect, and how MongoDB stores them"),
    ("undo", "Undo the last thing added here"),
    ("quit", "Quit"),
]
TEMPLATES: Choices = [
    ("top", "READY  'The 10 movies with the most X'  (one value per movie, ranked)"),
    ("genre", "READY  'How many / how much / what average, per genre'"),
    ("year", "READY  'How many / how much / what average, per release year'"),
    ("language", "READY  'How many / how much / what average, per language'"),
    ("user_years", "READY  'One user's ratings per year'  (how many, average)"),
    ("movie_values", "READY  'How one movie was rated'  (how many 0.5s, 1s, ... 5s)"),
    ("rating_years", "READY  'All ratings per year'  (how many, average)"),
    ("grouped", "READY  'How many / how much / average per ...'  (you choose the group)"),
    ("join", "READY  'Show columns from several tables'  (the joins are done for you)"),
    ("free", "YOU WRITE THE SQL  only the files are made; for anything not listed above"),
]
READY: dict[str, tuple[str, str, str, str, str, str]] = {
    "user_years": (
        "ratings",
        "year",
        "ratings=count, average_rating=avg:rating",
        "user_id",
        "year asc",
        "user_ratings_per_year",
    ),
    "movie_values": (
        "ratings",
        "rating",
        "ratings=count",
        "movie_id",
        "rating asc",
        "movie_rating_values",
    ),
    "rating_years": (
        "ratings",
        "year",
        "ratings=count, average_rating=avg:rating",
        "",
        "year asc",
        "ratings_by_year",
    ),
}
SOURCES_HELP = {
    "movies": "one row per movie: language, release date, genres, runtime, rating totals",
    "ratings": "one row per rating: user, movie, value (0.5 to 5) and date",
}
KEYS_HELP = {
    "language": "the movie's original language (en, fr, ...)",
    "year": "the year (of release for movies, of the rating for ratings)",
    "genre": "the genre; a movie with three genres counts in each of them",
    "rating": "the rating value: 0.5, 1.0, ... 5.0",
    "user_id": "the user who rated",
    "movie_id": "the movie that was rated",
}
FILTERS_HELP = {
    "genre": "only movies of one genre (the benchmark uses Drama)",
    "year": "only one year (the benchmark uses 1995)",
    "language": "only movies in one original language (the benchmark uses en)",
    "min_ratings": "only movies with at least N ratings (the benchmark uses 20)",
    "user_id": "only the ratings of one user (the benchmark uses the busiest)",
    "movie_id": "only the ratings of one movie (the benchmark uses the busiest)",
}
FIELDS_HELP = {
    "rating_count": "how many ratings the movie has",
    "rating_sum": "the sum of its ratings",
    "runtime": "minutes",
    "budget": "dollars",
    "revenue": "dollars",
    "tmdb_vote_average": "TMDB's own average vote (0 to 10)",
    "tmdb_vote_count": "how many votes TMDB has",
    "tmdb_popularity": "TMDB's popularity score",
    "rating": "the rating value (0.5 to 5)",
    "average_rating": "the average of its ratings (rating_sum / rating_count)",
}
MEASURES_HELP: Choices = [
    ("count", "count the rows"),
    ("sum", "add up a field"),
    ("avg", "the average of a field"),
    ("max", "the largest value of a field"),
    ("min", "the smallest value of a field"),
    ("ratio", "the average rating, weighted by ratings (rating_sum / rating_count)"),
]
READ_PARAMETERS: dict[str, tuple[str, str, str]] = {
    "user_id": ("UserId", "inputs.user_id", "a user (the benchmark uses the busiest)"),
    "movie_id": ("MovieId", "inputs.movie_id", "a movie (the benchmark uses the busiest)"),
    "person_id": ("PersonId", "inputs.person_id", "a person (the benchmark uses the busiest)"),
    "genre": ("str", "cls.GENRE", "a genre name (the benchmark uses Drama)"),
    "year": ("int", "cls.YEAR", "a year (the benchmark uses 1995)"),
    "language": ("str", '"en"', "a language code (the benchmark uses en)"),
    "min_ratings": ("int", "cls.MIN_RATINGS", "a minimum of ratings (the benchmark uses 20)"),
    "limit": ("int", "cls.LIMIT", "how many rows at most (the benchmark uses 20)"),
}
WRITE_PARAMETERS: dict[str, tuple[str, str]] = {
    "user_id": ("UserId", "the user"),
    "movie_id": ("MovieId", "the movie"),
    "person_id": ("PersonId", "a person (cast or crew)"),
    "rating": ("Rating", "a rating value, 0.5 to 5 in steps of 0.5"),
    "location": ("GeoPoint", "a place (latitude, longitude)"),
    "genre_id": ("GenreId", "a genre"),
}
LIMITS: Choices = [
    ("10", "10 rows"),
    ("20", "20 rows"),
    ("limit", "a parameter of the method (the benchmark passes 20)"),
    ("", "every row"),
]


NOTHING_TICKED = "Nothing ticked: press space on a line to tick it, then Enter (Ctrl-C quits)"


class CancelledError(Exception):
    pass


class Prompter(Protocol):
    def text(
        self, prompt: str, *, default: str | None = None, check: Check | None = None
    ) -> str: ...

    def select(self, prompt: str, choices: Choices, *, default: str | None = None) -> str: ...

    def checkbox(self, prompt: str, choices: Choices, *, required: bool = False) -> list[str]: ...

    def confirm(self, prompt: str, *, default: bool = False) -> bool: ...


def problem(check: Check | None, value: str) -> str | None:
    if check is None:
        return None
    try:
        check(value)
    except scaffold.ScaffoldError as error:
        return str(error)
    return None


class PlainPrompter:
    def _input(self, prompt: str) -> str:
        try:
            return input(prompt).strip()
        except EOFError as exc:
            raise CancelledError from exc

    def text(self, prompt: str, *, default: str | None = None, check: Check | None = None) -> str:
        shown = f" [Enter = {default}]" if default else ""
        while True:
            answer = self._input(f"> {prompt}{shown}: ") or (default or "")
            if not answer and default is None:
                print("  this one needs an answer")
                continue
            error = problem(check, answer)
            if error is None:
                return answer
            print(f"  {error}; try again")

    def _options(self, choices: Choices) -> None:
        width = max(len(value) for value, _ in choices)
        for number, (value, label) in enumerate(choices, 1):
            print(f"  {number}) {value or '-':<{width}}  {label}")

    def _pick(self, answer: str, choices: Choices) -> str | None:
        values = [value for value, _ in choices]
        if answer in values:
            return answer
        if answer.isdigit() and 1 <= int(answer) <= len(values):
            return values[int(answer) - 1]
        return None

    def select(self, prompt: str, choices: Choices, *, default: str | None = None) -> str:
        self._options(choices)
        fallback = choices[0][0] if default is None else default
        while True:
            answer = self._input(f"> {prompt} (number) [Enter = {fallback or 'the last'}]: ")
            picked = fallback if not answer else self._pick(answer, choices)
            if picked is not None:
                return picked
            print(f"  type a number from 1 to {len(choices)}; try again")

    def checkbox(self, prompt: str, choices: Choices, *, required: bool = False) -> list[str]:
        self._options(choices)
        while True:
            answer = self._input(f"> {prompt} (numbers separated by commas, Enter = none): ")
            parts = [part.strip() for part in answer.split(",") if part.strip()]
            picked = [self._pick(part, choices) for part in parts]
            if required and not picked:
                print("  nothing chosen: type at least one number; try again")
                continue
            if all(value is not None for value in picked):
                return [value for value in picked if value is not None]
            print(f"  type numbers from 1 to {len(choices)}; try again")

    def confirm(self, prompt: str, *, default: bool = False) -> bool:
        shown = "(Y/n)" if default else "(y/N)"
        answer = self._input(f"> {prompt} {shown}: ").lower()
        return default if not answer else answer in {"y", "yes", "s", "sim"}


class FancyPrompter:
    def __init__(self) -> None:
        import questionary  # noqa: PLC0415 - only when a terminal can show it

        self._q = questionary

    @staticmethod
    def _answer(value: Any) -> Any:  # noqa: ANN401 - whatever questionary returns
        if value is None:
            raise CancelledError
        return value

    def text(self, prompt: str, *, default: str | None = None, check: Check | None = None) -> str:
        def validate(value: str) -> bool | str:
            value = value.strip() or (default or "")
            if not value and default is None:
                return "this one needs an answer"
            return problem(check, value) or True

        answer = self._q.text(prompt, default=default or "", validate=validate).ask()
        return str(self._answer(answer)).strip() or (default or "")

    def select(self, prompt: str, choices: Choices, *, default: str | None = None) -> str:
        options = [
            self._q.Choice(f"{value or '-'}  {label}", value=value) for value, label in choices
        ]
        chosen = next((o for o in options if o.value == default), options[0])
        return str(self._answer(self._q.select(prompt, choices=options, default=chosen).ask()))

    def checkbox(self, prompt: str, choices: Choices, *, required: bool = False) -> list[str]:
        options = [self._q.Choice(f"{value}  {label}", value=value) for value, label in choices]

        while True:
            answer = self._q.checkbox(
                prompt, choices=options, instruction="(space ticks a line, Enter when done)"
            ).ask()
            picked = [str(value) for value in self._answer(answer)]
            if picked or not required:
                return picked
            print(f"  {NOTHING_TICKED}")

    def confirm(self, prompt: str, *, default: bool = False) -> bool:
        return bool(self._answer(self._q.confirm(prompt, default=default).ask()))


class Runner:
    def __init__(self, root: Path) -> None:
        self._root = root

    def run(self, command: list[str]) -> int:
        print(f"\n$ {' '.join(command)}")
        return subprocess.run(command, cwd=self._root, check=False).returncode  # noqa: S603 - make targets of this repository


def say(title: str, lines: list[str] | None = None) -> None:
    print(f"\n{title}")
    for line in lines or []:
        print(f"  {line}")


class CsvColumn:
    def __init__(self, name: str, values: list[str]) -> None:
        self.name = name
        self.values = [value for value in values if value not in {"", "[]", "nan"}]

    def example(self) -> str:
        sample = self.values[0] if self.values else "(always empty)"
        return sample if len(sample) <= EXAMPLE_WIDTH else sample[: EXAMPLE_WIDTH - 3] + "..."

    def list_key(self) -> str | None:
        first = self.values[0] if self.values else ""
        if not first.startswith("[{"):
            return None
        items = ast.literal_eval(first)
        keys = [key for key in items[0] if key != "name"]
        return keys[0] if keys else None

    def kind(self) -> str | None:
        if not self.values:
            return None
        if set(self.values) <= {"True", "False"}:
            return "bool"
        if all(re.fullmatch(r"-?\d+", value) for value in self.values):
            return "bigint" if max(abs(int(v)) for v in self.values) > INT_LIMIT else "int"
        if all(re.fullmatch(r"-?\d+(\.\d+)?([eE]-?\d+)?", value) for value in self.values):
            return "float"
        if max(len(value) for value in self.values) <= TEXT_LIMIT:
            return "str"
        return None

    def expression(self, kind: str) -> str:
        cell = f'source["{self.name}"]'
        if kind == "bool":
            return f'{cell} == "True"'
        if kind in {"int", "bigint", "float"}:
            return f'pd.to_numeric({cell}, errors="coerce")'
        return cell


class Wizard:
    STEPS: ClassVar[tuple[str, ...]] = ("read", "write", "csv", "computed", "retype")

    def __init__(
        self, root: Path, prompter: Prompter, runner: Runner, *, no_format: bool = False
    ) -> None:
        self._root = root
        self._ask = prompter
        self._runner = runner
        self._no_format = no_format

    def run(self) -> int:
        say(
            "make new: add to the project without remembering every file",
            [
                "Arrows move, Enter chooses, space ticks. Ctrl-C quits at any time.",
                "Nothing is written until you say yes at the end.",
            ],
        )
        last = MENU[0][0]
        while True:
            choice = self._ask.select("What do you want to do?", MENU, default=last)
            last = choice
            if choice == "quit":
                return 0
            if choice in {"map", "undo"}:
                if choice == "map":
                    self._map()
                else:
                    scaffold.undo(self._root)
                self._ask.text("Press Enter to go back to the menu", default="")
                continue
            commands = getattr(self, f"_{choice}")()
            if commands and self._generate(commands):
                self._next_steps(commands)
                return 0

    def _read_file(self, path: Path) -> str:
        return (self._root / path).read_text(encoding="utf-8")

    def _next_read(self) -> str:
        numbers = [int(n) for n in re.findall(r'"R(\d+)":', self._read_file(scaffold.PLANNED))]
        return f"R{max(numbers, default=0) + 1}"

    def _free_code(self, value: str) -> None:
        if not scaffold.OPERATION.match(value):
            msg = "the code is R and a number, like R11"
            raise scaffold.ScaffoldError(msg)
        if f'"{value}":' in self._read_file(scaffold.PLANNED):
            msg = f"{value} already exists"
            raise scaffold.ScaffoldError(msg)

    def _new_method(self, contract: Path) -> Check:
        def check(value: str) -> None:
            if not scaffold.valid_name(value):
                msg = "lowercase letters, digits and _, starting with a letter (not a Python word)"
                raise scaffold.ScaffoldError(msg)
            if f"def {value}(" in self._read_file(contract):
                msg = f"{value} already exists"
                raise scaffold.ScaffoldError(msg)

        return check

    def _read(self) -> list[list[str]]:
        template = self._ask.select("Which kind of query?", TEMPLATES)
        code = self._ask.text(
            "Its code, like R11 (press Enter to use the next free one)",
            default=self._next_read(),
            check=self._free_code,
        )
        if template == "free":
            return [["read", code, *self._free_read()]]
        if template == "join":
            return [["read", code, *self._join()]]
        if template == "top":
            options, name = self._top()
        elif template in READY:
            options, name = self._ready(template)
        else:
            options, name = self._grouped(template)
        name = self._ask.text(
            "Give it a name (press Enter to keep the suggestion)",
            default=name,
            check=self._new_method(scaffold.READER_CONTRACT),
        )
        return [["read", code, name, *options]]

    def _ready(self, template: str) -> tuple[list[str], str]:
        source, key, measures, condition, order, name = READY[template]
        say("Ready-made", [f"from {source}, one row per {key}: {measures}"])
        options = ["--from", source, "--group", key, "--agg", measures, "--order", order]
        return options + (["--filter", condition] if condition else []), name

    def _top(self) -> tuple[list[str], str]:
        source = scaffold.SOURCES["movies"]
        fields = [*source.values, scaffold.TopMovies.AVERAGE]
        say("The movies table", schema_map.table_lines(["movies"]))
        field = self._ask.select(
            "Rank the movies by which value?",
            [(name, FIELDS_HELP.get(name, "")) for name in fields],
        )
        direction = self._ask.select(
            "Biggest or smallest first?", [("desc", "biggest first"), ("asc", "smallest first")]
        )
        options = ["--top", field, "--order", direction]
        options += self._filters("movies", exclude=set())
        options += self._limit(default="10")
        return options, f"top_movies_by_{field}"

    def _grouped(self, template: str) -> tuple[list[str], str]:
        if template == "grouped":
            source = self._ask.select("Which rows does it go through?", list(SOURCES_HELP.items()))
            keys = scaffold.SOURCES[source].keys
            key = self._ask.select("One result row per", [(k, KEYS_HELP[k]) for k in keys])
        else:
            source, key = "movies", template
        say(f"The {source} table", schema_map.table_lines([source]))
        measures = self._measures(source, key)
        names = [key, *(item.partition("=")[0] for item in measures)]
        options = ["--from", source, "--group", key, "--agg", ", ".join(measures)]
        options += self._filters(source, exclude={key})
        order = self._ask.select(
            "Sort the answer by which column?",
            [(name, "the group" if name == key else "") for name in names],
            default=names[1],
        )
        direction = self._ask.select(
            "Biggest or smallest first?", [("desc", "biggest first"), ("asc", "smallest first")]
        )
        options += ["--order", f"{order} {direction}", *self._limit(default="")]
        return options, f"{source}_per_{key}"

    def _measures(self, source: str, key: str) -> list[str]:
        values = scaffold.SOURCES[source].values
        kinds = [(k, label) for k, label in MEASURES_HELP if k != "ratio" or source == "movies"]
        measures: list[str] = []
        names = {key}
        while True:
            kind = self._ask.select("What to compute for each row of the result?", kinds)
            field = ""
            if kind not in {"count", "ratio"}:
                field = self._ask.select(
                    "Of which column?", [(name, FIELDS_HELP.get(name, "")) for name in values]
                )
            suggestion = self._measure_name(source, kind, field, names)

            def check(value: str) -> None:
                if not scaffold.valid_name(value) or value in names:
                    msg = "a new name: lowercase, digits and _ (not used above, not a Python word)"
                    raise scaffold.ScaffoldError(msg)

            name = self._ask.text("Name of this column", default=suggestion, check=check)
            names.add(name)
            spec = {"count": "count", "ratio": "ratio:rating_sum/rating_count"}.get(
                kind, f"{kind}:{field}"
            )
            measures.append(f"{name}={spec}")
            say("So far", [", ".join(measures)])
            if not self._ask.confirm("Add another column?", default=False):
                return measures

    @staticmethod
    def _measure_name(source: str, kind: str, field: str, used: set[str]) -> str:
        special = {
            ("count", ""): "movies" if source == "movies" else "ratings",
            ("ratio", ""): "average_rating",
            ("sum", "rating_count"): "ratings",
            ("avg", "rating"): "average_rating",
        }
        name = special.get((kind, field), f"{kind}_{field}")
        number = 2
        base = name
        while name in used:
            name = f"{base}_{number}"
            number += 1
        return name

    def _filters(self, source: str, *, exclude: set[str]) -> list[str]:
        conditions = [
            (name, FILTERS_HELP[name])
            for name in scaffold.SOURCES[source].conditions
            if name not in exclude
        ]
        picked = self._ask.checkbox(
            "Only some rows? Tick a filter (each one is a value you pass in), or Enter for all",
            conditions,
        )
        return ["--filter", ", ".join(picked)] if picked else []

    def _limit(self, *, default: str) -> list[str]:
        limit = self._ask.select("How many rows at most?", LIMITS, default=default)
        return ["--limit", limit] if limit else []

    def _join(self) -> list[str]:
        tables = self._pick_tables(
            "Which tables do you need? Tick with space (the first one is where it starts)",
            required=True,
        )
        columns = scaffold_joins.usable_columns(tables)
        say("Dates and locations are left out: they come back different from each database.")
        shape = self._ask.select(
            "What should each row of the answer be?",
            [
                ("list", "one row per match: e.g. every rating with its movie title"),
                (
                    "group",
                    "one row per value, with a count, total or average: e.g. movies per actor",
                ),
            ],
        )
        question = (
            "Which columns do you want to see? Tick them with space"
            if shape == "list"
            else "One row per what? Tick the column(s) to group by (e.g. people.name)"
        )
        picked = self._ask.checkbox(question, list(columns), required=True)
        measures = self._join_measures(columns) if shape == "group" else []
        collections = {schema_map.in_mongo(table)[0] for table in tables}
        while True:
            where = self._ask.checkbox(
                "Only some rows? Tick a column to keep rows where it equals a value (Enter = all)",
                [
                    (name, scaffold_joins.PLANNED.get(tuple(name.split(".")), "you give the value"))
                    for name, _ in columns
                ],
            )
            if where or len(collections) == 1:
                break
            say(
                "Careful: with no filter, MongoDB joins EVERY document of "
                + " and ".join(sorted(collections))
                + ".",
                [
                    "That is a $lookup per document: minutes per call (MySQL uses its indexes).",
                    "make time runs each query 31 times, so a level could take hours.",
                    "A filter such as ratings.user_id makes MongoDB start with a $match: fast.",
                ],
            )
            if self._ask.confirm("Keep it without a filter anyway?", default=False):
                break
        planned = self._planned(where)
        preview = scaffold_joins.JoinSelect(
            ", ".join(picked),
            where=", ".join(where),
            planned=planned,
            order="",
            limit="",
            measures=", ".join(measures),
        )
        names = [*preview.aliases, *(m.name for m in preview.measures)]
        say("The answer will have these columns", [", ".join(names)])
        order = self._ask.select(
            "Sort the answer by which column?", [(name, "") for name in names], default=names[-1]
        )
        direction = self._ask.select(
            "Biggest or smallest first?",
            [("desc", "biggest first"), ("asc", "smallest first")],
            default="desc" if measures else "asc",
        )
        limit = self._limit(default="20")
        name = self._ask.text(
            "Give it a name (press Enter to keep the suggestion)",
            default="_".join(dict.fromkeys(table for table in tables)),
            check=self._new_method(scaffold.READER_CONTRACT),
        )
        options = [name, "--select", ", ".join(picked), "--order", f"{order} {direction}"]
        if measures:
            options += ["--measures", ", ".join(measures)]
        if where:
            options += ["--where", ", ".join(where)]
        if planned:
            options += ["--planned", planned]
        return options + limit

    def _join_measures(self, columns: list[tuple[str, str]]) -> list[str]:
        numbers = [(name, kind) for name, kind in columns if kind in {"int", "float"}]
        kinds = [
            ("count", "count the rows"),
            ("sum", "add up a number column"),
            ("avg", "the average of a number column"),
            ("max", "the largest value"),
            ("min", "the smallest value"),
        ]
        measures: list[str] = []
        used: set[str] = set()
        while True:
            kind = self._ask.select("What to calculate for each row of the answer?", kinds)
            target = ""
            if kind != "count":
                target = self._ask.select(
                    "Of which column?", numbers if kind in {"sum", "avg"} else list(columns)
                )
            suggestion = "total" if kind == "count" else f"{kind}_{target.split('.')[1]}"
            while suggestion in used:
                suggestion += "_2"

            def check(value: str) -> None:
                if not scaffold.valid_name(value) or value in used:
                    msg = "a new name: lowercase letters, digits and _ (not used yet)"
                    raise scaffold.ScaffoldError(msg)

            name = self._ask.text(
                "Give this column a name (press Enter to keep the suggestion)",
                default=suggestion,
                check=check,
            )
            used.add(name)
            measures.append(f"{name}={kind}" + (f":{target}" if target else ""))
            say("Calculated so far", [", ".join(measures)])
            if not self._ask.confirm("Calculate something else too?", default=False):
                return measures

    def _planned(self, where: list[str]) -> str:
        known = [scaffold_joins.PLANNED.get(tuple(name.split("."))) for name in where]
        if all(value is not None for value in known):
            return ""
        values = []
        for name, value in zip(where, known, strict=True):
            values.append(
                value
                or self._ask.text(
                    f'Value the benchmark passes for {name} (e.g. 5, "Drama", inputs.user_id)'
                )
            )
        return ", ".join(values)

    def _free_read(self) -> list[str]:
        used = self._pick_tables("Which tables does the query need? (space ticks)")
        start = schema_map.in_mongo(used[0])[0] if used else "movies"
        name = self._ask.text("Give it a name", check=self._new_method(scaffold.READER_CONTRACT))
        columns = self._ask.text(
            "Name the answer columns, with commas (any names; the same as after AS in the SQL)",
            check=scaffold.parse_fields,
        )
        typed = ", ".join(f"{f.name}: {f.annotation}" for f in scaffold.parse_fields(columns))
        say("Read as", [typed, "(a type comes from the name; write name: type to choose it)"])
        say(
            "What the query receives",
            [
                "The values your WHERE (MySQL) and $match (MongoDB) compare with.",
                "E.g. user_id for 'the ratings of one user', limit for 'only the first N rows'.",
                "Tick nothing if it reads all the data. The test value in brackets is set for you.",
            ],
        )
        picked = self._ask.checkbox(
            "Which values does it receive? Tick with space, or Enter for none",
            [(name, text) for name, (_, _, text) in READ_PARAMETERS.items()],
        )
        positional = [p for p in picked if p != "limit"]
        params = ", ".join(f"{p}: {READ_PARAMETERS[p][0]}" for p in positional)
        planned = ", ".join(READ_PARAMETERS[p][1] for p in positional)
        if "limit" in picked:
            params = f"{params}, *, limit: int" if params else "*, limit: int"
            planned = f"{planned}, limit=cls.LIMIT" if planned else "limit=cls.LIMIT"
        collection = self._ask.select(
            "Which MongoDB collection does it start from? (Enter keeps the one shown above)",
            [
                ("movies", "movie fields, totals, embedded genres and top cast"),
                ("ratings", "every rating, with the user's location copied in"),
                ("users", "users and their rating totals"),
                ("credits", "every cast and crew credit"),
            ],
            default=start,
        )
        options = [name, "--fields", columns, "--collection", collection]
        return options + (["--params", params, "--planned", planned] if params else [])

    def _write(self) -> list[list[str]]:
        template = self._ask.select(
            "What kind of change?",
            [
                ("movie_field", "READY  'Change one value of a movie'  (e.g. its runtime)"),
                (
                    "move_user",
                    "READY  'Move a user to a new place'  (MongoDB also fixes the copy "
                    "in each of their ratings)",
                ),
                (
                    "rename_genre",
                    "READY  'Rename a genre'  (MongoDB renames it inside every movie that has it)",
                ),
                ("free", "YOU WRITE IT  only the files and the transaction are made"),
            ],
        )
        if template == "free":
            return [self._free_write()]
        field = ""
        if template == "movie_field":
            field = self._ask.select(
                "Which value of the movie should change?",
                [(name, kind) for name, kind in scaffold_writes.movie_fields()],
            )
        suggestion = {"movie_field": f"set_movie_{field}"}.get(template, template)
        name = self._ask.text(
            "Give it a name (press Enter to keep the suggestion)",
            default=suggestion,
            check=self._new_method(scaffold.WRITER_CONTRACT),
        )
        command = ["write", name, "--template", template]
        return [command + (["--field", field] if field else [])]

    def _free_write(self) -> list[str]:
        say(
            "The tables a write usually touches",
            [
                *schema_map.table_lines(["users", "ratings"]),
                "movies: ..., rating_count, rating_sum  (the totals every rating changes)",
            ],
        )
        name = self._ask.text(
            "Give it a name, e.g. move_user",
            check=self._new_method(scaffold.WRITER_CONTRACT),
        )
        picked = self._ask.checkbox(
            "What does it receive? Tick with space, or Enter for nothing",
            [(param, text) for param, (_, text) in WRITE_PARAMETERS.items()],
        )
        params = ", ".join(f"{p}: {WRITE_PARAMETERS[p][0]}" for p in picked)
        return ["write", name, *(["--params", params] if params else [])]

    def _csv_columns(self, *, include_used: bool = False) -> list[CsvColumn]:
        path = self._root / MOVIES_CSV
        if not path.exists():
            say(f"{MOVIES_CSV} is not here: run make data first.")
            return []
        with path.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            rows = [row for _, row in zip(range(CSV_SAMPLE), reader, strict=False)]
            header = reader.fieldnames or []
        used = set(re.findall(r'source\["(\w+)"\]', self._read_file(scaffold.MOVIES_TRANSFORMER)))
        used = set() if include_used else used | {"id"}
        return [CsvColumn(name, [row[name] for row in rows]) for name in header if name not in used]

    def _csv(self) -> list[list[str]]:
        choices: Choices = []
        commands: dict[str, list[str]] = {}
        for column in self._csv_columns():
            key = column.list_key()
            if key is not None:
                preset = next(
                    (n for n, (src, _, _) in scaffold.LISTS.items() if src == column.name), None
                )
                name = preset or column.name
                commands[column.name] = (
                    ["list", name]
                    if preset
                    else ["list", name, "--source", column.name, "--key", key, "--id", f"{name}_id"]
                )
                label = f"a list: tables {name} + movie_{name} in MySQL, an array in MongoDB"
            else:
                kind = column.kind()
                if kind is None:
                    continue
                commands[column.name] = [
                    "column",
                    column.name,
                    "--type",
                    kind,
                    "--expr",
                    column.expression(kind),
                ]
                label = f"a {kind} column"
            choices.append((column.name, f"{label}   e.g. {column.example()}"))
        if not choices:
            say("Every usable column of the CSV is already in the project.")
            return []
        picked = self._ask.checkbox(
            "Which CSV columns do you want? Tick with space", choices, required=True
        )
        return [commands[name] for name in picked]

    def _table(self) -> list[list[str]]:
        say(
            "Where the data comes from",
            [
                "movies_metadata.csv  one row per movie: its columns can go in the new table",
                "keywords.csv, credits.csv  only lists, already loaded (keywords, credits)",
                "links.csv, ratings.csv  already loaded (movielens_id, ratings)",
                "world-cities  one row per city, nothing links it to the movies",
            ],
        )
        columns = [
            column
            for column in self._csv_columns(include_used=True)
            if column.kind() is not None and column.list_key() is None and column.name != "id"
        ]
        choices = [(c.name, f"{c.kind()}   e.g. {c.example()}") for c in columns]
        picked = self._ask.checkbox(
            "Which movies_metadata.csv columns go in the new table? Tick with space",
            choices,
            required=True,
        )
        kinds = {c.name: c.kind() for c in columns}

        def check(value: str) -> None:
            if not value.startswith("movie_") or not scaffold.valid_name(value):
                msg = "start the name with movie_, then lowercase letters, digits and _"
                raise scaffold.ScaffoldError(msg)
            if value in schema_map.tables():
                msg = f"{value} already exists"
                raise scaffold.ScaffoldError(msg)

        name = self._ask.text(
            "Give the table a name (press Enter to keep the suggestion)",
            default="movie_details",
            check=check,
        )
        mongo = self._ask.select(
            "How does MongoDB keep it?",
            [
                (
                    "embed",
                    "inside each movie document: read with the movie, no $lookup "
                    "(bigger movie documents)",
                ),
                (
                    "collection",
                    "in its own collection, _id = movie_id: smaller movies, but a $lookup "
                    "to read both together",
                ),
            ],
        )
        listed = ", ".join(f"{column}:{kinds[column]}" for column in picked)
        return [["table", name, "--columns", listed, "--mongo", mongo]]

    def _map(self) -> None:
        say(
            "Tick the tables you want to see together (space), then Enter.",
            ["Tick nothing and press Enter to see every table at once."],
        )
        if not self._pick_tables("Which tables?"):
            print("\n".join(schema_map.mysql_lines([])))
            print()
            print("\n".join(schema_map.mongo_lines([])))

    def _pick_tables(self, question: str, *, required: bool = False) -> list[str]:
        picked = self._ask.checkbox(
            question, list(schema_map.table_help().items()), required=required
        )
        if not picked:
            return []
        say("Their columns", schema_map.table_lines(picked))
        shared = schema_map.shared_columns(picked)
        if shared:
            say("Careful: the same column name in more than one table", shared)
        say("MySQL: the joins", schema_map.joins(picked))
        say("MongoDB: the same", schema_map.mongo_steps(picked))
        return picked

    def _generate(self, commands: list[list[str]]) -> bool:
        options = ["--root", str(self._root), *(["--no-format"] if self._no_format else [])]
        for command in commands:
            if scaffold.main([*options, "--dry-run", *command]) != 0:
                say("Nothing was written. Back to the menu.")
                return False
            self._show_query(command)
        if not self._ask.confirm("Write these files now?", default=True):
            say("Nothing was written.")
            return False
        for number, command in enumerate(commands):
            more = ["--more"] if number else []
            if scaffold.main([*options, *more, *command]) != 0:
                say("Stopped. Use Undo in the menu to go back.")
                return False
        if any(command[0] in {"column", "list", "table"} for command in commands):
            self._runner.run(["make", "schemas"])
        say("Changed your mind? Choose 'Undo' in make new, or run make new-undo.")
        return True

    def _show_query(self, command: list[str]) -> None:
        if command[0] != "read" or not {"--group", "--top", "--select"} & set(command):
            return
        arguments = scaffold.parse_arguments(["--root", str(self._root), *command])
        query = scaffold.grouped_read(arguments, "PreviewDto")
        say("The SQL for MySQL", [line.strip() for line in query.sql])
        say("The pipeline for MongoDB", [query.pipeline])

    def _next_steps(self, commands: list[list[str]]) -> None:
        kinds = {command[0] for command in commands}
        if kinds & {"column", "list", "table"}:
            say(
                "The new columns exist in the code and in schemas/, not yet in the databases.",
                ["make rebuild deletes both databases and loads them again, then runs verify."],
            )
            if self._ask.confirm("Rebuild both databases now? (a few minutes)", default=False):
                self._runner.run(["make", "rebuild"])
            return
        if self._ask.confirm("Check the code now? (make check, about 20 s)", default=True):
            self._runner.run(["make", "check"])
        if "write" in kinds:
            self._try_write(commands[0])
            return
        if "read" in kinds:
            code = commands[0][1]
            if not {"--group", "--top", "--select"} & set(commands[0]):
                name = commands[0][2]
                say(
                    f"{code} is not ready to run yet: its SQL and pipeline are empty.",
                    [
                        f"1. {scaffold.MYSQL_QUERIES}: the SQL of {name.upper()}",
                        f"2. {scaffold.MONGO_PIPELINES}: return the pipeline in {name}()",
                        "3. make answers, to compare both databases",
                        "The joins and $lookups shown earlier are the start of both.",
                    ],
                )
                return
            if self._ask.confirm(
                f"Run {code} on both databases and compare? (make answers)", default=True
            ):
                started = time.time()
                self._runner.run(["make", "answers"])
                self._show_answer(code, started)

    def _try_write(self, command: list[str]) -> None:
        if "--template" not in command:
            name = command[1]
            say(
                "This write is not ready yet: you write what it changes.",
                [
                    f"1. {scaffold.MYSQL_WRITER}: _{name}() (lock the movie, then the user, then "
                    "the row)",
                    f"2. {scaffold.MONGO_WRITER}: _{name}() (session=session in every call)",
                    "3. make check",
                ],
            )
            return
        text = self._read_file(scaffold.TIMED_STEPS)
        numbers = re.findall(r'"W(\d+)"', text)
        operation = f"W{max(map(int, numbers))}"
        say(
            f"It is {operation} now: make time measures it next to W1 to W5.",
            [
                "Trying it runs it on a test movie or user in both databases (nothing real",
                "changes), then make verify checks that both databases still match.",
            ],
        )
        if self._ask.confirm(f"Try {operation} on both databases now?", default=True):
            only = f"ARGS=--only {operation} --runs 2 --warmup 0 --label check"
            self._runner.run(["make", "time", only])
            self._runner.run(["make", "verify"])

    def _show_answer(self, code: str, started: float) -> None:
        files = [
            path
            for path in (self._root / RESULTS).glob("*answers*.md")
            if path.stat().st_mtime >= started
        ]
        if not files:
            return
        text = max(files, key=lambda path: path.stat().st_mtime).read_text(encoding="utf-8")
        section = re.search(rf"^## {code}:.*?(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
        if section:
            print(f"\n{section.group(0).strip()}")


def prompter() -> Prompter:
    if sys.stdin.isatty() and sys.stdout.isatty():
        try:
            return FancyPrompter()
        except ImportError:
            pass
    return PlainPrompter()


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[0]) if argv else Path()
    try:
        return Wizard(root, prompter(), Runner(root)).run()
    except (CancelledError, KeyboardInterrupt):
        print("\ncancelled: nothing more was changed")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
