# AI-GENERATED. Built after the project, only to try schema changes, queries and writes
# quickly while mirroring the project's own patterns. The project itself never used it:
# it is an extra that makes the repository feel like the scaffolding of Laravel and other
# frameworks (make new, make map, make new-undo).

# ruff: noqa: T201 - a command-line map: it prints

from __future__ import annotations

import argparse
import shutil
import sys
import textwrap
from collections import deque
from typing import TYPE_CHECKING, Any

from reldoc.ingestion.mongo.MongoLoadPlan import MongoLoadPlan
from reldoc.ingestion.mysql.MySQLSchema import MySQLSchema

if TYPE_CHECKING:
    from sqlalchemy import Table

REFERENCES = {
    "movie_id": "movies",
    "user_id": "users",
    "person_id": "people",
}
COPIES = {
    ("ratings", "location"): "a copy of users.location, kept in step by every write",
    ("movies", "main_cast"): "a copy of the top 10 cast (people.name + cast_credits), in order",
    ("movies", "directors"): "a copy of the directors (people.name + crew_credits)",
    ("movies", "collection"): "embedded {id, name}; MySQL: collections",
}
EMBEDDED_LISTS = "embedded [{{id, name}}]; MySQL: {table} + movie_{table}"


def tables() -> dict[str, Table]:
    return {table.name: table for table in MySQLSchema.tables()}


def column_line(table: Table, name: str) -> str:
    column = table.c[name]
    marks = []
    if column.primary_key:
        marks.append("PK")
    marks += [f"-> {fk.target_fullname}" for fk in column.foreign_keys]
    if not column.nullable and not column.primary_key:
        marks.append("NOT NULL")
    return f"    {name:<22} {column.type!s:<16} {' '.join(marks)}".rstrip()


def mysql_lines(names: list[str]) -> list[str]:
    known = tables()
    lines = ["MySQL tables (-> is a foreign key: the column points to that table)"]
    for name in names or list(known):
        table = known[name]
        lines.append(f"  {name}")
        lines += [column_line(table, column.name) for column in table.columns]
    return lines


TABLES_HELP = {
    "movies": "one row per movie, with its rating totals",
    "ratings": "one row per rating: user, movie, value, date",
    "users": "one row per user, with location and rating totals",
    "genres": "genre names (linked to movies by movie_genres)",
    "movie_genres": "which movie has which genre",
    "companies": "company names (linked by movie_companies)",
    "movie_companies": "which movie was made by which company",
    "keywords": "keyword names (linked by movie_keywords)",
    "movie_keywords": "which movie has which keyword",
    "collections": "collections such as Toy Story Collection",
    "people": "actors and crew: name, gender",
    "cast_credits": "who acted in which movie, with the character and order",
    "crew_credits": "who worked on which movie, with department and job",
}
IN_MONGO = {
    "movies": ("movies", "", ""),
    "collections": ("movies", "collection", "an embedded object"),
    "genres": ("movies", "genres", "an embedded array: $unwind it for one genre per row"),
    "movie_genres": ("movies", "genres", "an embedded array"),
    "companies": ("movies", "companies", "an embedded array"),
    "movie_companies": ("movies", "companies", "an embedded array"),
    "keywords": ("movies", "keywords", "an embedded array"),
    "movie_keywords": ("movies", "keywords", "an embedded array"),
    "users": ("users", "", ""),
    "ratings": ("ratings", "", ""),
    "people": ("people", "", ""),
    "cast_credits": ("credits", "", 'the credits with type "cast"'),
    "crew_credits": ("credits", "", 'the credits with type "crew"'),
}


def embedded_array(table: str) -> str | None:
    known = tables()
    if table.startswith("movie_") and table.removeprefix("movie_") in known:
        return table.removeprefix("movie_")
    if f"movie_{table}" in known:
        return table
    return None


def embedded_object(table: str) -> bool:
    movies = MongoLoadPlan.SCHEMAS["movies"].get("properties", {})
    return movies.get(table, {}).get("bsonType") == "object" and table.startswith("movie_")


def own_collection(table: str) -> bool:
    original = {collection for collection, _, _ in IN_MONGO.values()}
    return table in MongoLoadPlan.SCHEMAS and table not in original


def lookups() -> dict[tuple[str, str], tuple[str, str]]:
    found = dict(LOOKUPS)
    for name in MongoLoadPlan.SCHEMAS:
        if own_collection(name):
            found[name, "movies"] = ("_id", "_id")
            found["movies", name] = ("_id", "_id")
    return found


def in_mongo(table: str) -> tuple[str, str, str]:
    if table in IN_MONGO:
        return IN_MONGO[table]
    if embedded_object(table):
        return "movies", table, "an embedded object inside each movie"
    if own_collection(table):
        return table, "", "its own collection: _id is the movie_id"
    array = embedded_array(table)
    if array is None:
        msg = f"the table {table} has no place in MongoDB that this map knows"
        raise SystemExit(msg)
    return "movies", array, "an embedded array: $unwind it for one item per row"


def table_help() -> dict[str, str]:
    found = dict(TABLES_HELP)
    for name in tables():
        array = embedded_array(name)
        if name not in found and array is not None:
            found[name] = (
                f"which movie has which {array}"
                if name.startswith("movie_")
                else f"{name} names (linked to movies by movie_{name})"
            )
        elif name not in found:
            found[name] = "values of each movie, added with make new"
    return found


LOOKUPS = {
    ("ratings", "movies"): ("_id.movie_id", "_id"),
    ("ratings", "users"): ("_id.user_id", "_id"),
    ("credits", "movies"): ("movie_id", "_id"),
    ("credits", "people"): ("person_id", "_id"),
    ("movies", "ratings"): ("_id", "_id.movie_id"),
    ("movies", "credits"): ("_id", "movie_id"),
    ("users", "ratings"): ("_id", "_id.user_id"),
    ("people", "credits"): ("_id", "person_id"),
}


def width() -> int:
    return max(60, min(shutil.get_terminal_size().columns, 120))


def table_lines(names: list[str]) -> list[str]:
    known = tables()
    lines = []
    for name in names:
        table = known[name]
        columns = []
        for column in table.columns:
            links = [fk.column.table.name for fk in column.foreign_keys]
            columns.append(f"{column.name} (-> {links[0]})" if links else column.name)
        lines.append(f"{name}  ({table_help().get(name, '')})")
        lines += textwrap.wrap(
            ", ".join(columns), width() - 6, initial_indent="    ", subsequent_indent="    "
        )
    return lines


def shared_columns(names: list[str]) -> list[str]:
    known = tables()
    owners: dict[str, list[str]] = {}
    for name in names:
        for column in known[name].columns:
            owners.setdefault(column.name, []).append(name)
    shared = {column: where for column, where in owners.items() if len(where) > 1}
    if not shared:
        return []
    lines = [f"{column}: in {' and '.join(where)}" for column, where in shared.items()]
    example_column, where = next(iter(shared.items()))
    return [
        *lines,
        "In the SQL write the table first and give each its own name, e.g.",
        f"  {where[0]}.{example_column} AS {where[0]}_{example_column}, "
        f"{where[1]}.{example_column} AS {where[1]}_{example_column}",
        "Use those names as the columns of the result.",
    ]


def nearest(joined: set[str], targets: list[str]) -> tuple[str, list[tuple[str, str]]]:
    graph = neighbours()
    previous: dict[str, tuple[str, str] | None] = dict.fromkeys(sorted(joined))
    queue = deque(sorted(joined))
    while queue:
        current = queue.popleft()
        if current in targets:
            steps: list[tuple[str, str]] = []
            while (link := previous[current]) is not None:
                steps.append((current, link[1]))
                current = link[0]
            target = steps[0][0] if steps else current
            return target, list(reversed(steps))
        for table, on in graph[current]:
            if table not in previous:
                previous[table] = (current, on)
                queue.append(table)
    msg = f"no foreign keys link {', '.join(sorted(joined))} and {', '.join(targets)}"
    raise SystemExit(msg)


def joins(names: list[str]) -> list[str]:
    if not names:
        return []
    joined, lines = {names[0]}, [f"FROM {names[0]}"]
    remaining = [name for name in names[1:] if name != names[0]]
    while remaining:
        _, steps = nearest(joined, remaining)
        for table, on in steps:
            if table not in joined:
                joined.add(table)
                lines.append(f"JOIN {table} ON {on}")
        remaining = [name for name in remaining if name not in joined]
    return lines


def collection_path(start: str, end: str) -> list[tuple[str, str]]:
    previous: dict[str, str | None] = {start: None}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for source, target in lookups():
            if source == current and target not in previous:
                previous[target] = current
                queue.append(target)
    steps: list[tuple[str, str]] = []
    current = end
    while end in previous and (before := previous[current]) is not None:
        steps.append((before, current))
        current = before
    return list(reversed(steps))


def mongo_steps(names: list[str]) -> list[str]:
    if not names:
        return []
    start = in_mongo(names[0])[0]
    lines = [f"start from the {start} collection"]
    prefix = {start: ""}
    for name in names:
        collection, field, note = in_mongo(name)
        for source, target in collection_path(start, collection):
            if target in prefix:
                continue
            local, foreign = lookups()[source, target]
            lines.append(
                f'{{"$lookup": {{"from": "{target}", "localField": "{prefix[source]}{local}", '
                f'"foreignField": "{foreign}", "as": "{target}"}}}}'
            )
            lines.append(f'{{"$unwind": "${target}"}}   ({target} fields are now {target}.x)')
            prefix[target] = f"{target}."
        if field:
            lines.append(f"{name}: no join, it is {prefix[collection]}{field}, {note}")
        elif note:
            lines.append(f"{name}: {note}")
    if "ratings" in prefix and "users" not in prefix:
        lines.append("the user's location is already copied into each rating (location)")
    return lines


def neighbours() -> dict[str, list[tuple[str, str]]]:
    graph: dict[str, list[tuple[str, str]]] = {name: [] for name in tables()}
    for name, table in tables().items():
        for fk in table.foreign_keys:
            target = fk.column.table.name
            on = f"{target}.{fk.column.name} = {name}.{fk.parent.name}"
            graph[name].append((target, on))
            graph[target].append((name, on))
    return graph


def join_path(start: str, end: str) -> list[str]:
    graph = neighbours()
    for name in (start, end):
        if name not in graph:
            msg = f"no table '{name}'; the tables are {', '.join(sorted(graph))}"
            raise SystemExit(msg)
    previous: dict[str, tuple[str, str] | None] = {start: None}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for target, on in graph[current]:
            if target not in previous:
                previous[target] = (current, on)
                queue.append(target)
    if end not in previous:
        return [f"no foreign keys link {start} and {end}"]
    steps: list[str] = []
    current = end
    while (link := previous[current]) is not None:
        steps.append(f"  JOIN {current} ON {link[1]}")
        current = link[0]
    return [f"  FROM {start}", *reversed(steps)]


def mongo_fields(properties: dict[str, Any], indent: str) -> list[str]:
    lines = []
    for name, spec in properties.items():
        kind = spec.get("bsonType") or "one of " + ", ".join(map(str, spec.get("enum", [])))
        lines.append(f"{indent}{name:<22} {kind!s}")
        if isinstance(spec.get("properties"), dict) and name != "location":
            lines += mongo_fields(spec["properties"], indent + "  ")
    return lines


def mongo_notes(collection: str, properties: dict[str, Any]) -> list[str]:
    notes = []
    for name, spec in properties.items():
        if (collection, name) in COPIES:
            notes.append(f"    {name}: {COPIES[collection, name]}")
        elif spec.get("bsonType") == "array" and collection == "movies":
            notes.append(f"    {name}: {EMBEDDED_LISTS.format(table=name)}")
    keys = {**properties, **properties.get("_id", {}).get("properties", {})}
    for name in keys:
        target = REFERENCES.get(name)
        if target and target != collection:
            field = (
                f"_id.{name}" if name in properties.get("_id", {}).get("properties", {}) else name
            )
            notes.append(
                f"    {field} -> {target}._id: a reference; join with "
                f'{{"$lookup": {{"from": "{target}", "localField": "{field}", '
                f'"foreignField": "_id", "as": "..."}}}}'
            )
    return notes


def mongo_lines(names: list[str]) -> list[str]:
    lines = ["MongoDB collections (what is embedded, copied or referenced)"]
    for name, schema in MongoLoadPlan.SCHEMAS.items():
        if names and name not in names:
            continue
        properties = schema.get("properties", {})
        lines.append(f"  {name}")
        lines += mongo_fields(properties, "    ")
        notes = mongo_notes(name, properties)
        if notes:
            lines.append("   notes:")
            lines += notes
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The tables, their links and the documents")
    parser.add_argument("names", nargs="*", help="only these tables and collections")
    parser.add_argument("--path", nargs="+", metavar="TABLE", help="the joins between tables")
    arguments = parser.parse_args(argv)
    if arguments.path:
        print("\n".join(table_lines(arguments.path)))
        print("\nMySQL:")
        print("\n".join(f"  {line}" for line in joins(arguments.path)))
        print("\nMongoDB:")
        print("\n".join(f"  {line}" for line in mongo_steps(arguments.path)))
        return 0
    known = tables()
    mysql = [name for name in arguments.names if name in known]
    mongo = [name for name in arguments.names if name in MongoLoadPlan.SCHEMAS]
    unknown = set(arguments.names) - set(mysql) - set(mongo)
    if unknown:
        print(f"unknown: {', '.join(sorted(unknown))}", file=sys.stderr)
        return 1
    if mysql or not arguments.names:
        print("\n".join(mysql_lines(mysql)))
        print()
    if mongo or not arguments.names:
        print("\n".join(mongo_lines(mongo)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
