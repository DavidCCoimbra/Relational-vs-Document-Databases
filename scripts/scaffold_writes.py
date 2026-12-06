# AI-GENERATED. Built after the project, only to try schema changes, queries and writes
# quickly while mirroring the project's own patterns. The project itself never used it:
# it is an extra that makes the repository feel like the scaffolding of Laravel and other
# frameworks (make new, make map, make new-undo).

from __future__ import annotations

import scaffold
import schema_map
from scaffold_joins import python_type

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection

TEMPLATES = ("movie_field", "move_user", "rename_genre")
LOCKED_FIELDS = {"movie_id", "rating_count", "rating_sum", "collection_id"}
TIMED_VALUES = {"int": "100", "float": "1.5", "str": '"timed"', "bool": "True"}
TIMED_GENRE = ("GenreId(16)", '"Animation"')


def movie_fields() -> list[tuple[str, str]]:
    found = []
    for column in schema_map.tables()["movies"].columns:
        kind = python_type(column)
        if kind is not None and column.name not in LOCKED_FIELDS:
            found.append((column.name, kind))
    return found


def movie_field(name: str, field: str) -> scaffold.WriteBody:
    kinds = dict(movie_fields())
    if field not in kinds:
        msg = f"--field is a movie column you can change: {', '.join(kinds)}"
        raise scaffold.ScaffoldError(msg)
    kind = kinds[field]
    long = MoviesCollection.SCHEMA["properties"][field].get("bsonType") == "long"
    constant = name.upper()
    return scaffold.WriteBody(
        params=f"movie_id: MovieId, value: {kind}",
        constants=[
            f"    {constant}: ClassVar[TextClause] = text(",
            f'        "UPDATE movies SET {field} = :value WHERE movie_id = :movie_id"',  # noqa: S608 - generated source, not a query
            "    )",
        ],
        mysql=[
            "changed = connection.execute(",
            f'    MySQLQueries.{constant}, {{"movie_id": movie_id, "value": value}}',
            ")",
            "if not changed.rowcount:",
            "    raise NotFoundError.movie(movie_id)",
        ],
        mongo=[
            *(["stored = Int64(value)"] if long else []),
            "changed = self._movies.update_one(",
            f'    {{"_id": movie_id}}, {{"$set": {{"{field}": {"stored" if long else "value"}}}}},',
            "    session=session,",
            ")",
            "if not changed.matched_count:",
            "    raise NotFoundError.movie(movie_id)",
        ],
        mongo_imports=[("bson", "Int64")] if long else [],
        timed_call=f"store.{name}(new_movie.movie_id, {TIMED_VALUES[kind]})",
        timed_setup="store.add_movie(new_movie)",
        timed_teardown="store.delete_movie(new_movie.movie_id)",
    )


def move_user(name: str) -> scaffold.WriteBody:
    constant = name.upper()
    return scaffold.WriteBody(
        params="user_id: UserId, location: GeoPoint",
        constants=[
            f"    {constant}: ClassVar[TextClause] = text(",
            "        f\"UPDATE users SET location = {_POINT.format('location')}\"  "
            "# noqa: S608 - fixed constants, no input",
            '        " WHERE user_id = :user_id"',
            "    )",
        ],
        mysql=[
            'params = {"user_id": user_id, "location": MySQLQueries.location(location)}',
            f"changed = connection.execute(MySQLQueries.{constant}, params)",
            "if not changed.rowcount:",
            "    raise NotFoundError.user(user_id)",
        ],
        mongo=[
            'point = MongoDocumentFactory.user(user_id, location)["location"]',
            "changed = self._users.update_one(",
            '    {"_id": user_id}, {"$set": {"location": point}}, session=session',
            ")",
            "if not changed.matched_count:",
            "    raise NotFoundError.user(user_id)",
            "own_ratings = MongoPipelines.user_ratings(user_id)",
            "self._ratings.update_many(",
            '    own_ratings, {"$set": {"location": point}}, session=session',
            ")",
        ],
        mongo_imports=[],
        timed_call=f"store.{name}(user, GeoPoint(1.0, 1.0))",
        timed_setup=(
            "(store.add_user(user, cls.RESERVED_LOCATION), "
            "store.rate_movie(cls._rating(user, inputs)))"
        ),
        timed_teardown="store.delete_user(user)",
    )


def rename_genre(name: str) -> scaffold.WriteBody:
    constant = name.upper()
    genre, original = TIMED_GENRE
    return scaffold.WriteBody(
        params="genre_id: GenreId, new_name: str",
        constants=[
            f"    {constant}: ClassVar[TextClause] = text(",
            '        "UPDATE genres SET name = :new_name WHERE genre_id = :genre_id"',
            "    )",
        ],
        mysql=[
            "changed = connection.execute(",
            f'    MySQLQueries.{constant}, {{"genre_id": genre_id, "new_name": new_name}}',
            ")",
            "if not changed.rowcount:",
            '    msg = f"genre {genre_id}"',
            "    raise NotFoundError(msg)",
        ],
        mongo=[
            "self._movies.update_many(",
            '    {"genres.id": genre_id},',
            '    {"$set": {"genres.$[genre].name": new_name}},',
            '    array_filters=[{"genre.id": genre_id}],',
            "    session=session,",
            ")",
        ],
        mongo_imports=[],
        timed_call=f'store.{name}({genre}, "Animation (timed)")',
        timed_setup="",
        timed_teardown=f"store.{name}({genre}, {original})",
    )


def body(template: str, name: str, field: str) -> scaffold.WriteBody:
    if template == "movie_field":
        return movie_field(name, field)
    if template == "move_user":
        return move_user(name)
    return rename_genre(name)
