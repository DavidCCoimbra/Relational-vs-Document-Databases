# AI-GENERATED. Built after the project, only to try schema changes, queries and writes
# quickly while mirroring the project's own patterns. The project itself never used it:
# it is an extra that makes the repository feel like the scaffolding of Laravel and other
# frameworks (make new, make map, make new-undo).

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING

import scaffold
import schema_map

if TYPE_CHECKING:
    from sqlalchemy import Column

IN_DOCUMENT = {
    ("movies", "movie_id"): "_id",
    ("movies", "collection_id"): "collection.id",
    ("users", "user_id"): "_id",
    ("people", "person_id"): "_id",
    ("ratings", "user_id"): "_id.user_id",
    ("ratings", "movie_id"): "_id.movie_id",
    ("cast_credits", "credit_id"): "_id",
    ("cast_credits", "character_name"): "character",
    ("cast_credits", "cast_order"): "order",
    ("crew_credits", "credit_id"): "_id",
    ("collections", "collection_id"): "collection.id",
    ("collections", "name"): "collection.name",
}
CREDIT_TYPES = {"cast_credits": "cast", "crew_credits": "crew"}
PLANNED = {
    ("genres", "name"): "cls.GENRE",
    ("movies", "original_language"): '"en"',
    ("movies", "rating_count"): "cls.MIN_RATINGS",
    ("users", "user_id"): "inputs.user_id",
    ("ratings", "user_id"): "inputs.user_id",
    ("movies", "movie_id"): "inputs.movie_id",
    ("ratings", "movie_id"): "inputs.movie_id",
    ("people", "person_id"): "inputs.person_id",
    ("cast_credits", "person_id"): "inputs.person_id",
    ("crew_credits", "person_id"): "inputs.person_id",
}
UNSUPPORTED = (
    "dates and locations differ between the two drivers; use a grouped query (year) for dates"
)


def python_type(column: Column[object]) -> str | None:
    try:
        kind = column.type.python_type
    except NotImplementedError:
        return None
    names = {int: "int", float: "float", Decimal: "float", str: "str", bool: "bool"}
    return names.get(kind)


def usable_columns(tables: list[str]) -> list[tuple[str, str]]:
    known = schema_map.tables()
    found = []
    for table in tables:
        for column in known[table].columns:
            kind = python_type(column)
            if kind is not None:
                found.append((f"{table}.{column.name}", kind))
    return found


@dataclass(frozen=True)
class JoinMeasure:
    name: str
    kind: str
    columns: tuple[tuple[str, str], ...]
    annotation: str


KINDS = ("count", "sum", "avg", "min", "max", "ratio")


class JoinSelect:
    def __init__(  # noqa: PLR0913 - one value per command-line option
        self,
        select: str,
        *,
        where: str,
        planned: str,
        order: str,
        limit: str,
        measures: str = "",
    ) -> None:
        self.columns = [self._column(item) for item in scaffold.split_top_level(select)]
        if not self.columns:
            msg = "--select needs at least one table.column"
            raise scaffold.ScaffoldError(msg)
        self.where = [self._column(item) for item in scaffold.split_top_level(where)]
        self.measures = [self._measure(item) for item in scaffold.split_top_level(measures)]
        measured = [column for measure in self.measures for column in measure.columns]
        tables: list[str] = []
        for table, _ in [*self.columns, *measured, *self.where]:
            if table not in tables:
                tables.append(table)
        self.tables = tables
        try:
            self.joins = schema_map.joins(tables)
        except SystemExit as error:
            raise scaffold.ScaffoldError(str(error)) from error
        self.chain = [line.split()[1] for line in self.joins]
        if {"cast_credits", "crew_credits"} <= set(self.chain):
            msg = "cast_credits and crew_credits together are not supported; pick one"
            raise scaffold.ScaffoldError(msg)
        self.aliases = self._aliases(self.columns)
        clash = {m.name for m in self.measures} & set(self.aliases)
        if clash or len({m.name for m in self.measures}) != len(self.measures):
            msg = f"each measure needs its own name, not a column name: {sorted(clash)}"
            raise scaffold.ScaffoldError(msg)
        self.parameters = self._parameters()
        self.given_values = [part for part in scaffold.split_top_level(planned) if part]
        self.order, self.descending = self._order(order)
        self.limit = limit
        self.collection = schema_map.in_mongo(self.chain[0])[0]

    @staticmethod
    def _column(item: str) -> tuple[str, str]:
        table, dot, name = item.strip().partition(".")
        known = schema_map.tables()
        if not dot or table not in known or name not in known[table].c:
            msg = f"'{item}' is not a table.column of the schema"
            raise scaffold.ScaffoldError(msg)
        if python_type(known[table].c[name]) is None:
            msg = f"{item}: {UNSUPPORTED}"
            raise scaffold.ScaffoldError(msg)
        return table, name

    def _measure(self, item: str) -> JoinMeasure:
        name, _, spec = (part.strip() for part in item.partition("="))
        kind, _, target = spec.partition(":")
        if not scaffold.valid_name(name) or kind not in KINDS:
            msg = f"each measure is 'name=kind:table.column' with kind in {KINDS}, got '{item}'"
            raise scaffold.ScaffoldError(msg)
        if kind == "count":
            return JoinMeasure(name, kind, (), "int")
        parts = target.split("/") if kind == "ratio" else [target]
        columns = tuple(self._column(part) for part in parts)
        if len(columns) != (2 if kind == "ratio" else 1):
            msg = f"ratio needs table.a/table.b, got '{item}'"
            raise scaffold.ScaffoldError(msg)
        kinds = [python_type(schema_map.tables()[t].c[c]) for t, c in columns]
        if kind in {"sum", "avg", "ratio"} and any(k not in {"int", "float"} for k in kinds):
            msg = f"{item}: sum, avg and ratio need a number column"
            raise scaffold.ScaffoldError(msg)
        annotation = {
            "sum": kinds[0] or "float",
            "avg": "float | None",
            "ratio": "float | None",
        }.get(kind, f"{kinds[0]} | None")
        return JoinMeasure(name, kind, columns, annotation)

    @staticmethod
    def _aliases(columns: list[tuple[str, str]]) -> list[str]:
        names = [name for _, name in columns]
        aliases = []
        for table, name in columns:
            alias = name if names.count(name) == 1 and name != "name" else f"{table}_{name}"
            if not scaffold.valid_name(alias):
                alias = f"{table}_{name}"
            aliases.append(alias)
        return aliases

    def _parameters(self) -> list[tuple[str, str, str, str]]:
        found = []
        names = [name for _, name in self.where]
        for table, name in self.where:
            parameter = name if names.count(name) == 1 and name != "name" else f"{table}_{name}"
            kind = python_type(schema_map.tables()[table].c[name]) or "str"
            found.append((parameter, kind, table, name))
        return found

    def _order(self, order: str) -> tuple[str, bool]:
        name, _, direction = order.strip().partition(" ")
        names = [*self.aliases, *(m.name for m in self.measures)]
        name = name or names[0]
        direction = direction.strip().lower() or "asc"
        if name not in names or direction not in {"asc", "desc"}:
            msg = f"--order is 'column asc|desc' with a column of {names}, got '{order}'"
            raise scaffold.ScaffoldError(msg)
        return name, direction == "desc"

    def fields(self) -> tuple[scaffold.Parameter, ...]:
        known = schema_map.tables()
        fields = []
        for (table, name), alias in zip(self.columns, self.aliases, strict=True):
            column = known[table].c[name]
            kind = python_type(column) or "str"
            optional = column.nullable and not column.primary_key
            fields.append(
                scaffold.Parameter(
                    alias, f"{kind} | None" if optional else kind, keyword_only=False
                )
            )
        fields += [
            scaffold.Parameter(m.name, m.annotation, keyword_only=False) for m in self.measures
        ]
        return tuple(fields)

    def signature(self) -> scaffold.Signature:
        parameters = [
            scaffold.Parameter(name, kind, keyword_only=False)
            for name, kind, _, _ in self.parameters
        ]
        if self.limit == "limit":
            parameters.append(scaffold.Parameter("limit", "int", keyword_only=True))
        return scaffold.Signature(tuple(parameters))

    def planned(self) -> str:
        if self.given_values:
            values = list(self.given_values)
        else:
            values = []
            for _, _, table, name in self.parameters:
                value = PLANNED.get((table, name))
                if value is None:
                    msg = f"no benchmark value known for {table}.{name}: give --planned"
                    raise scaffold.ScaffoldError(msg)
                values.append(value)
        if len(values) != len(self.parameters):
            msg = f"--planned needs {len(self.parameters)} values, one per --where column"
            raise scaffold.ScaffoldError(msg)
        if self.limit == "limit":
            values.append("limit=cls.LIMIT")
        return ", ".join(values)

    def _ordering(self) -> list[tuple[str, bool]]:
        kinds = {field.name: field.annotation for field in self.fields()}
        rest = [name for name in kinds if name != self.order]
        rest.sort(key=lambda alias: kinds[alias].startswith("str"))
        return [(self.order, self.descending), *((alias, False) for alias in rest)]

    def sql(self) -> tuple[str, ...]:
        keys = [f"{table}.{name}" for table, name in self.columns]
        selected = [f"{key} AS {alias}" for key, alias in zip(keys, self.aliases, strict=True)]
        selected += [f"{self._measure_sql(m)} AS {m.name}" for m in self.measures]
        lines = [f"SELECT {selected[0]}"]
        for item in selected[1:]:
            top, divided, bottom = item.partition(" / ")
            lines += [f", {top}", f" / {bottom}"] if divided else [f", {item}"]
        lines += [f" {line}" for line in self.joins]
        for number, (parameter, _, table, name) in enumerate(self.parameters):
            lines.append(f" {'WHERE' if number == 0 else 'AND'} {table}.{name} = :{parameter}")
        if self.measures:
            lines.append(f" GROUP BY {', '.join(keys)}")
        ordering = [f"{alias} {'DESC' if down else 'ASC'}" for alias, down in self._ordering()]
        lines += [f" ORDER BY {ordering[0]}", *(f", {item}" for item in ordering[1:])]
        if self.limit:
            lines.append(f" LIMIT {':limit' if self.limit == 'limit' else int(self.limit)}")
        return tuple(lines)

    @staticmethod
    def _measure_sql(measure: JoinMeasure) -> str:
        columns = [f"{table}.{name}" for table, name in measure.columns]
        if measure.kind == "count":
            return "COUNT(*)"
        if measure.kind == "sum":
            return f"COALESCE(SUM({columns[0]}), 0)"
        if measure.kind == "avg":
            return f"CAST(SUM({columns[0]}) AS DOUBLE) / NULLIF(COUNT({columns[0]}), 0)"
        if measure.kind == "ratio":
            return f"CAST(SUM({columns[0]}) AS DOUBLE) / NULLIF(SUM({columns[1]}), 0)"
        return f"{measure.kind.upper()}({columns[0]})"

    def _grouped(self, prefix: dict[str, str]) -> list[object]:
        key = {
            alias: f"${self._path(table, name, prefix)}"
            for (table, name), alias in zip(self.columns, self.aliases, strict=True)
        }
        group: dict[str, object] = {"_id": key}
        projection: dict[str, object] = {"_id": 0}
        for alias in self.aliases:
            projection[alias] = {"$ifNull": [f"$_id.{alias}", None]}
        for measure in self.measures:
            paths = [f"${self._path(table, name, prefix)}" for table, name in measure.columns]
            if measure.kind == "count":
                group[measure.name] = {"$sum": 1}
                projection[measure.name] = 1
            elif measure.kind in {"sum", "min", "max"}:
                group[measure.name] = {f"${measure.kind}": paths[0]}
                projection[measure.name] = 1
            else:
                top, bottom = f"{measure.name}_top", f"{measure.name}_bottom"
                group[top] = {"$sum": paths[0]}
                group[bottom] = (
                    {"$sum": paths[1]}
                    if measure.kind == "ratio"
                    else {"$sum": {"$cond": [{"$gt": [paths[0], None]}, 1, 0]}}
                )
                projection[measure.name] = {
                    "$cond": [
                        {"$gt": [f"${bottom}", 0]},
                        {"$divide": [f"${top}", f"${bottom}"]},
                        None,
                    ]
                }
        return [{"$group": group}, {"$project": projection}]

    def _path(self, table: str, name: str, prefix: dict[str, str]) -> str:
        collection = schema_map.in_mongo(table)[0]
        if schema_map.embedded_object(table) or schema_map.own_collection(table):
            if name == "movie_id":
                return f"{prefix[collection]}_id"
            inside = f"{table}." if schema_map.embedded_object(table) else ""
            return f"{prefix[collection]}{inside}{name}"
        array = schema_map.embedded_array(table)
        if array is not None:
            if name == "movie_id":
                return f"{prefix[collection]}_id"
            return f"{prefix[collection]}{array}.{'name' if name == 'name' else 'id'}"
        return prefix[collection] + IN_DOCUMENT.get((table, name), name)

    def _lookups(self, prefix: dict[str, str]) -> list[object]:
        stages: list[object] = []
        for table in self.chain:
            collection = schema_map.in_mongo(table)[0]
            for source, target in schema_map.collection_path(self.collection, collection):
                if target in prefix:
                    continue
                local, foreign = schema_map.lookups()[source, target]
                stages.append(
                    {
                        "$lookup": {
                            "from": target,
                            "localField": f"{prefix[source]}{local}",
                            "foreignField": foreign,
                            "as": target,
                        }
                    }
                )
                stages.append({"$unwind": f"${target}"})
                prefix[target] = f"{target}."
            if table in CREDIT_TYPES and table != self.chain[0]:
                stages.append({"$match": {f"{prefix['credits']}type": CREDIT_TYPES[table]}})
        return stages

    def pipeline(self) -> str:
        prefix = {self.collection: ""}
        stages: list[object] = []
        early = {
            self._path(table, name, prefix): scaffold.Code(parameter)
            for parameter, _, table, name in self.parameters
            if schema_map.in_mongo(table)[0] == self.collection
        }
        if early:
            stages.append({"$match": early})
        if self.chain[0] in CREDIT_TYPES:
            stages.append({"$match": {"type": CREDIT_TYPES[self.chain[0]]}})
        stages += self._lookups(prefix)
        movies = prefix.get("movies", "")
        unwound = []
        for table in self.chain:
            array = schema_map.embedded_array(table)
            if array is not None and array not in unwound:
                unwound.append(array)
                stages.append({"$unwind": f"${movies}{array}"})
        if "collections" in self.chain:
            stages.append({"$match": {f"{movies}collection": {"$exists": True}}})
        late = {
            self._path(table, name, prefix): scaffold.Code(parameter)
            for parameter, _, table, name in self.parameters
            if schema_map.in_mongo(table)[0] != self.collection
            or schema_map.embedded_array(table) is not None
        }
        if late:
            stages.append({"$match": late})
        if self.measures:
            stages += self._grouped(prefix)
        else:
            projection: dict[str, object] = {"_id": 0}
            for (table, name), alias in zip(self.columns, self.aliases, strict=True):
                projection[alias] = {"$ifNull": [f"${self._path(table, name, prefix)}", None]}
            stages.append({"$project": projection})
        stages.append({"$sort": {alias: -1 if down else 1 for alias, down in self._ordering()}})
        if self.limit:
            stages.append(
                {"$limit": scaffold.Code("limit") if self.limit == "limit" else int(self.limit)}
            )
        return scaffold.py(stages)
