# AI-GENERATED. Built after the project, only to try schema changes, queries and writes
# quickly while mirroring the project's own patterns. The project itself never used it:
# it is an extra that makes the repository feel like the scaffolding of Laravel and other
# frameworks (make new, make map, make new-undo).

from __future__ import annotations

import ast
import importlib.util
import shutil
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

REPOSITORY = Path(__file__).parents[3]
SCRIPT = REPOSITORY / "scripts" / "scaffold.py"


def load_scaffold() -> ModuleType:
    spec = importlib.util.spec_from_file_location("scaffold", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["scaffold"] = module
    spec.loader.exec_module(module)
    return module


scaffold = load_scaffold()

TOUCHED = [
    scaffold.READER_CONTRACT,
    scaffold.WRITER_CONTRACT,
    scaffold.COMPOSED,
    scaffold.MYSQL_READER,
    scaffold.MYSQL_WRITER,
    scaffold.MYSQL_QUERIES,
    scaffold.MYSQL_MAPPER,
    scaffold.MONGO_READER,
    scaffold.MONGO_WRITER,
    scaffold.MONGO_PIPELINES,
    scaffold.MONGO_MAPPER,
    scaffold.PLANNED,
    scaffold.COMPOSITION_TEST,
    scaffold.MOVIES_TABLE,
    scaffold.MOVIES_COLLECTION,
    scaffold.MOVIES_TRANSFORMER,
    scaffold.MYSQL_VERIFY,
    scaffold.MONGO_VERIFY,
    scaffold.CELL_PARSER,
    scaffold.MOVIE_ROWS,
    scaffold.STORE_PROBE,
    scaffold.ETL_TEST,
    scaffold.CATALOG_TABLES_TEST,
    scaffold.SCHEMA_TEST,
    scaffold.EQUIVALENCE_TEST,
    *scaffold.MOVIE_FIXTURES,
    scaffold.MONGO_PLAN,
    scaffold.MONGO_TEST,
]


@pytest.fixture
def root(tmp_path: Path) -> Path:
    for path in TOUCHED:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPOSITORY / path, tmp_path / path)
    (tmp_path / scaffold.RESULTS).mkdir(parents=True, exist_ok=True)
    return tmp_path


def run(root: Path, *argv: str) -> int:
    result: int = scaffold.main(["--root", str(root), "--no-format", *argv])
    return result


def text(root: Path, path: Path) -> str:
    return (root / path).read_text(encoding="utf-8")


def test_a_read_reaches_every_file_and_stays_valid_python(root: Path) -> None:
    status = run(
        root,
        "read",
        "R999",
        "probe_language",
        "--fields",
        "language: str, total: int, average_rating: float",
        "--params",
        "genre: str, *, limit: int",
        "--planned",
        "cls.GENRE, limit=cls.LIMIT",
        "--collection",
        "ratings",
    )

    assert status == 0
    dto = root / scaffold.RESULTS / "ProbeLanguageDto.py"
    assert "class ProbeLanguageDto:" in dto.read_text(encoding="utf-8")
    signature = "def probe_language(self, genre: str, *, limit: int)"
    assert signature in text(root, scaffold.READER_CONTRACT)
    assert "self._reader.probe_language(genre, limit=limit)" in text(root, scaffold.COMPOSED)
    assert 'PROBE_LANGUAGE: ClassVar[TextClause] = text("")' in text(root, scaffold.MYSQL_QUERIES)
    assert "float(row.average_rating)" in text(root, scaffold.MYSQL_MAPPER)
    assert '"genre": genre, "limit": limit' in text(root, scaffold.MYSQL_READER)
    assert "self._ratings.aggregate(MongoPipelines.probe_language(genre, limit=limit))" in (
        text(root, scaffold.MONGO_READER)
    )
    assert 'int(row["total"])' in text(root, scaffold.MONGO_MAPPER)
    assert '"R999": lambda: store.probe_language(cls.GENRE, limit=cls.LIMIT),' in text(
        root, scaffold.PLANNED
    )
    assert "('probe_language', ('genre',), {'limit': 'limit'})" in text(
        root, scaffold.COMPOSITION_TEST
    )
    for path in [*TOUCHED, dto.relative_to(root)]:
        ast.parse(text(root, path))


@pytest.mark.parametrize(
    ("path", "method"),
    [
        (scaffold.MYSQL_READER, "def probe_year("),
        (scaffold.MONGO_READER, "def probe_year("),
        (scaffold.MYSQL_WRITER, "def probe_touch("),
        (scaffold.MONGO_WRITER, "def probe_touch("),
    ],
)
def test_the_new_methods_come_after_the_constructor(root: Path, path: Path, method: str) -> None:
    run(root, "read", "R999", "probe_year", "--fields", "year: int")
    run(root, "write", "probe_touch", "--params", "user_id: UserId")

    source = text(root, path)
    assert source.index("def __init__(") < source.index(method)


def test_a_write_runs_inside_each_engines_transaction(root: Path) -> None:
    status = run(root, "write", "probe_write", "--params", "user_id: UserId, movie_id: MovieId")

    assert status == 0
    mysql = text(root, scaffold.MYSQL_WRITER)
    assert "self._probe_write(connection, user_id, movie_id)" in mysql
    assert "def _probe_write(self, connection: Connection, user_id: UserId" in mysql
    mongo = text(root, scaffold.MONGO_WRITER)
    assert "self._probe_write(session, user_id, movie_id)" in mongo
    assert "self._transaction(operation)" in mongo
    assert "self._writer.probe_write(user_id, movie_id)" in text(root, scaffold.COMPOSED)
    assert "('probe_write', ('user_id', 'movie_id'), {})" in text(root, scaffold.COMPOSITION_TEST)
    for path in TOUCHED:
        ast.parse(text(root, path))


def test_an_existing_name_changes_nothing(root: Path) -> None:
    before = {path: text(root, path) for path in TOUCHED}

    status = run(root, "read", "R999", "ratings_per_year", "--fields", "year: int")

    assert status == 1
    assert {path: text(root, path) for path in TOUCHED} == before
    assert not list((root / scaffold.RESULTS).iterdir())


def test_a_read_with_parameters_needs_its_planned_call(root: Path) -> None:
    status = run(
        root, "read", "R999", "probe_genre", "--fields", "n: int", "--params", "genre: str"
    )

    assert status == 1


def test_a_dry_run_writes_nothing(root: Path) -> None:
    before = {path: text(root, path) for path in TOUCHED}

    status = run(root, "--dry-run", "write", "probe_touch", "--params", "user_id: UserId")

    assert status == 0
    assert {path: text(root, path) for path in TOUCHED} == before


def test_a_grouped_read_writes_the_same_query_for_both_databases(root: Path) -> None:
    status = run(
        root,
        "read",
        "R999",
        "probe_languages",
        "--group",
        "language",
        "--agg",
        "movies=count, average_rating=ratio:rating_sum/rating_count",
        "--filter",
        "genre",
        "--order",
        "movies desc",
        "--limit",
        "limit",
    )

    assert status == 0
    sql = text(root, scaffold.MYSQL_QUERIES)
    assert '"SELECT m.original_language AS language"' in sql
    assert '" JOIN genres g ON g.genre_id = mg.genre_id"' in sql
    assert '" AND g.name = :genre"' in sql
    assert '" ORDER BY movies DESC, language"' in sql
    assert '" LIMIT :limit"' in sql
    pipelines = text(root, scaffold.MONGO_PIPELINES)
    assert "def probe_languages(genre: str, *, limit: int) -> Pipeline:" in pipelines
    assert '"genres.name": genre' in pipelines
    assert '{"$sort": {"movies": -1, "language": 1}}' in pipelines
    assert '{"$limit": limit}' in pipelines
    assert '"R999": lambda: store.probe_languages(cls.GENRE, limit=cls.LIMIT),' in text(
        root, scaffold.PLANNED
    )
    for path in TOUCHED:
        ast.parse(text(root, path))


def test_a_grouped_average_divides_doubles_in_both_databases() -> None:
    query = scaffold.Aggregation(
        "ratings", "year", measures="average=avg:rating", conditions="", order="", limit=""
    )

    assert ", CAST(SUM(r.rating) AS DOUBLE)" in query.sql()
    assert " / NULLIF(COUNT(r.rating), 0) AS average" in query.sql()
    assert '"$divide": ["$average_top", "$average_bottom"]' in query.pipeline()


@pytest.mark.parametrize(
    "options",
    [
        ["--group", "country", "--agg", "n=count"],
        ["--group", "language", "--agg", "n=median:runtime"],
        ["--group", "language", "--agg", "n=sum:title"],
        ["--group", "language", "--agg", "n=count", "--filter", "user_id"],
        ["--group", "language", "--agg", "n=count", "--order", "title desc"],
        ["--group", "language", "--agg", "n=count", "--fields", "n: int"],
    ],
)
def test_a_grouped_read_refuses_what_it_cannot_write(root: Path, options: list[str]) -> None:
    assert run(root, "read", "R999", "probe_refused", *options) == 1


def test_a_column_reaches_the_table_the_validator_the_etl_and_verify(root: Path) -> None:
    status = run(
        root,
        "column",
        "probe_profit",
        "--type",
        "int",
        "--expr",
        'movies["revenue"] - movies["budget"]',
    )

    assert status == 0
    assert 'Column("probe_profit", Integer),' in text(root, scaffold.MOVIES_TABLE)
    assert '"probe_profit": {"bsonType": "int"},' in text(root, scaffold.MOVIES_COLLECTION)
    assert 'movies["probe_profit"] = (movies["revenue"] - movies["budget"]).astype("Int64")' in (
        text(root, scaffold.MOVIES_TRANSFORMER)
    )
    assert '" probe_profit,"' in text(root, scaffold.MYSQL_VERIFY)
    assert '"probe_profit": doc.get("probe_profit"),' in text(root, scaffold.MONGO_VERIFY)
    for path in TOUCHED:
        ast.parse(text(root, path))


def test_editing_a_column_changes_its_type_in_both_databases(root: Path) -> None:
    run(root, "column", "probe_score", "--type", "int")

    status = run(root, "column", "probe_score", "--type", "float", "--edit")

    assert status == 0
    assert 'Column("probe_score", Double),' in text(root, scaffold.MOVIES_TABLE)
    assert '"probe_score": {"bsonType": "double"},' in text(root, scaffold.MOVIES_COLLECTION)


def test_a_column_that_exists_is_only_changed_with_edit(root: Path) -> None:
    assert run(root, "column", "runtime", "--type", "int") == 1
    assert run(root, "column", "probe_missing", "--type", "int", "--edit") == 1


def test_a_bigint_column_is_stored_as_a_long_in_mongodb(root: Path) -> None:
    status = run(root, "column", "probe_gross", "--type", "bigint")

    assert status == 0
    assert 'Column("probe_gross", BigInteger),' in text(root, scaffold.MOVIES_TABLE)
    collection = text(root, scaffold.MOVIES_COLLECTION)
    assert '"probe_gross": {"bsonType": "long"},' in collection
    assert 'for key in ("budget", "revenue", "probe_gross"):' in collection


def test_a_list_becomes_two_tables_in_mysql_and_an_array_in_mongodb(root: Path) -> None:
    status = run(
        root,
        "list",
        "probe_regions",
        "--source",
        "production_countries",
        "--key",
        "iso_3166_1",
        "--id",
        "region_id",
    )

    assert status == 0
    tables = text(root, scaffold.MOVIES_TABLE)
    assert 'Column("region_id", String(16), primary_key=True),' in tables
    assert '_link("movie_probe_regions", "region_id", "probe_regions")' in tables
    assert "def coded(value: Any, key: str)" in text(root, scaffold.CELL_PARSER)
    assert 'TmdbCellParser.coded(cell, "iso_3166_1")' in text(root, scaffold.MOVIES_TRANSFORMER)
    rows = text(root, scaffold.MOVIE_ROWS)
    assert (
        'TablePlanDto("movie_probe_regions", cls._links(rows, "probe_regions", "region_id"))'
        in rows
    )
    assert '"probe_regions": {"bsonType": "array"},' in text(root, scaffold.MOVIES_COLLECTION)
    assert '"movie_probe_regions",' in text(root, scaffold.STORE_PROBE)
    assert "SELECT region_id FROM movie_probe_regions" in text(root, scaffold.MYSQL_VERIFY)
    assert 'doc.get("probe_regions", [])' in text(root, scaffold.MONGO_VERIFY)
    assert '"production_countries": ["[]"] * 3,' in text(root, scaffold.ETL_TEST)
    for path in TOUCHED:
        ast.parse(text(root, path))


def test_the_known_lists_point_at_the_tmdb_columns_and_an_unknown_one_needs_them(
    root: Path,
) -> None:
    assert scaffold.LISTS["countries"] == ("production_countries", "iso_3166_1", "country_id")
    assert scaffold.LISTS["languages"] == ("spoken_languages", "iso_639_1", "language_id")
    assert run(root, "--dry-run", "list", "probe_unknown") == 1


def test_the_types_of_the_columns_come_from_their_names() -> None:
    fields = scaffold.parse_fields("language, total int, average_rating, user_id, best: float")

    assert [(f.name, f.annotation) for f in fields] == [
        ("language", "str"),
        ("total", "int"),
        ("average_rating", "float"),
        ("user_id", "int"),
        ("best", "float"),
    ]


@pytest.mark.parametrize("columns", ["class: int", "from", "total int extra", "Total: int"])
def test_a_column_that_python_cannot_use_is_refused(columns: str) -> None:
    with pytest.raises(scaffold.ScaffoldError):
        scaffold.parse_fields(columns)


def test_a_top_read_ranks_the_movies_by_one_field(root: Path) -> None:
    status = run(
        root, "read", "R999", "probe_top", "--top", "revenue", "--filter", "genre", "--limit", "10"
    )

    assert status == 0
    sql = text(root, scaffold.MYSQL_QUERIES)
    assert '" WHERE m.revenue IS NOT NULL"' in sql
    assert '" ORDER BY revenue DESC, movie_id"' in sql
    pipelines = text(root, scaffold.MONGO_PIPELINES)
    assert '{"$sort": {"revenue": -1, "movie_id": 1}}' in pipelines
    assert '"revenue": {"$ne": None}' in pipelines


def test_the_top_average_rating_divides_the_totals_in_both_databases() -> None:
    query = scaffold.TopMovies("average_rating", conditions="min_ratings", order="", limit="")

    assert ", CAST(m.rating_sum AS DOUBLE) / NULLIF(m.rating_count, 0) AS average_rating" in (
        query.sql()
    )
    assert '"$divide": ["$rating_sum", "$rating_count"]' in query.pipeline()


def test_undo_puts_back_what_the_last_generation_changed(root: Path) -> None:
    before = {path: text(root, path) for path in TOUCHED}
    run(root, "read", "R999", "probe_undo", "--group", "language", "--agg", "n=count")
    run(root, "--more", "write", "probe_undo_write", "--params", "user_id: UserId")

    status = scaffold.main(["--root", str(root), "undo"])

    assert status == 0
    assert {path: text(root, path) for path in TOUCHED} == before
    assert not (root / scaffold.RESULTS / "ProbeUndoDto.py").exists()
    assert scaffold.main(["--root", str(root), "undo"]) == 1


def test_a_new_table_is_embedded_in_each_movie_for_mongodb(root: Path) -> None:
    status = run(root, "table", "movie_probe", "--columns", "video:bool, status:str")

    assert status == 0
    tables = text(root, scaffold.MOVIES_TABLE)
    assert (
        'Column("movie_id", ForeignKey("movies.movie_id", ondelete="RESTRICT"), primary_key=True)'
        in (tables)
    )
    assert 'Column("video", Boolean),' in tables
    assert '"movie_probe": {"bsonType": "object"},' in text(root, scaffold.MOVIES_COLLECTION)
    assert '"movie_probe": doc.get("movie_probe"),' in text(root, scaffold.MONGO_VERIFY)
    assert '"movie_probe": 2,' in text(root, scaffold.EQUIVALENCE_TEST)
    for path in TOUCHED:
        ast.parse(text(root, path))


def test_a_new_table_can_be_its_own_collection(root: Path) -> None:
    status = run(
        root, "table", "movie_probe", "--columns", "popularity:float", "--mongo", "collection"
    )

    assert status == 0
    source = (root / scaffold.MONGO_COLLECTIONS_DIR / "MovieProbeCollection.py").read_text(
        encoding="utf-8"
    )
    assert '"popularity": {"bsonType": ["double", "int", "null"]},' in source
    plan = text(root, scaffold.MONGO_PLAN)
    assert "MovieProbeCollection.plan(tables)" in plan
    assert 'doc.pop("movie_probe", None)' in text(root, scaffold.MOVIES_COLLECTION)
    assert '"movie_probe"}' in text(root, scaffold.MONGO_TEST)
    ast.parse(source)


def test_a_new_table_name_starts_with_movie(root: Path) -> None:
    assert run(root, "table", "extras", "--columns", "video:bool") == 1
