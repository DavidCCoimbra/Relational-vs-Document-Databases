# AI-GENERATED. Built after the project, only to try schema changes, queries and writes
# quickly while mirroring the project's own patterns. The project itself never used it:
# it is an extra that makes the repository feel like the scaffolding of Laravel and other
# frameworks (make new, make map, make new-undo).

from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import ModuleType

REPOSITORY = Path(__file__).parents[3]


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, REPOSITORY / "scripts" / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


scaffold = load("scaffold")
schema_map = load("schema_map")
joins = load("scaffold_joins")
writes = load("scaffold_writes")
wizard = load("scaffold_wizard")

YES, NO = True, False
CSV_HEADER = "id,title,probe_flag,probe_regions,overview,homepage\n"
CSV_ROWS = [
    "862,Toy Story,False,\"[{'iso_3166_1': 'US', 'name': 'United States of America'}]\",o,h\n",
    "8844,Jumanji,True,[],o,h\n",
]


class ScriptedPrompter:
    def __init__(self, *answers: Any) -> None:
        self._answers = list(answers)
        self.asked: list[str] = []

    def _next(self, prompt: str) -> Any:
        self.asked.append(prompt)
        assert self._answers, f"no answer left for: {prompt}"
        return self._answers.pop(0)

    def text(
        self,
        prompt: str,
        *,
        default: str | None = None,
        check: Callable[[str], None] | None = None,
    ) -> str:
        answer = self._next(prompt)
        value = default if answer is None else answer
        assert value is not None
        if check is not None:
            check(value)
        return str(value)

    def select(
        self, prompt: str, choices: list[tuple[str, str]], *, default: str | None = None
    ) -> str:
        answer = self._next(prompt)
        value = (default if default is not None else choices[0][0]) if answer is None else answer
        assert value in [choice for choice, _ in choices], f"{value} not offered for {prompt}"
        return str(value)

    def checkbox(
        self, prompt: str, choices: list[tuple[str, str]], *, required: bool = False
    ) -> list[str]:
        answer = self._next(prompt)
        assert answer or not required, f"{prompt} needs at least one tick"
        offered = [choice for choice, _ in choices]
        assert all(value in offered for value in answer), f"{answer} not offered for {prompt}"
        return list(answer)

    def confirm(self, prompt: str, *, default: bool = False) -> bool:
        answer = self._next(prompt)
        return default if answer is None else bool(answer)


class FakeRunner:
    def __init__(self) -> None:
        self.commands: list[list[str]] = []

    def run(self, command: list[str]) -> int:
        self.commands.append(command)
        return 0


@pytest.fixture
def root(tmp_path: Path) -> Path:
    for path in [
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
        scaffold.TIMED_STEPS,
        scaffold.MONGO_PLAN,
        scaffold.MONGO_TEST,
    ]:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPOSITORY / path, tmp_path / path)
    (tmp_path / scaffold.RESULTS).mkdir(parents=True, exist_ok=True)
    csv = tmp_path / wizard.MOVIES_CSV
    csv.parent.mkdir(parents=True)
    csv.write_text(CSV_HEADER + "".join(CSV_ROWS), encoding="utf-8")
    return tmp_path


def text(root: Path, path: Path) -> str:
    return (root / path).read_text(encoding="utf-8")


def run(root: Path, *answers: Any) -> tuple[int, FakeRunner]:
    runner = FakeRunner()
    prompter = ScriptedPrompter(*answers)
    status = wizard.Wizard(root, prompter, runner, no_format=True).run()
    return status, runner


def test_a_count_per_genre_needs_only_enter_and_a_few_choices(root: Path) -> None:
    status, runner = run(
        root,
        *("read", "genre", None),
        *("count", None, NO),
        *([], None, None, "10", "probe_genre"),
        *(YES, NO, NO),
    )

    assert status == 0
    pipelines = text(root, scaffold.MONGO_PIPELINES)
    assert "def probe_genre(" in pipelines
    assert '{"$unwind": "$genres"}' in pipelines
    assert '" GROUP BY g.name"' in text(root, scaffold.MYSQL_QUERIES)
    assert runner.commands == []


def test_the_top_movies_by_revenue_and_its_checks_run_after(root: Path) -> None:
    status, runner = run(
        root,
        *("read", "top", None),
        *("revenue", "desc", ["genre"], "10", "probe_top"),
        *(YES, YES, NO),
    )

    assert status == 0
    assert '" ORDER BY revenue DESC, movie_id"' in text(root, scaffold.MYSQL_QUERIES)
    assert "def probe_top(genre: str) -> Pipeline:" in text(root, scaffold.MONGO_PIPELINES)
    assert runner.commands == [["make", "check"]]


def test_a_ready_made_query_asks_only_for_its_code_and_name(root: Path) -> None:
    status, _ = run(root, "read", "user_years", None, "probe_ready", YES, NO, NO)

    assert status == 0
    pipelines = text(root, scaffold.MONGO_PIPELINES)
    assert "def probe_ready(user_id: UserId) -> Pipeline:" in pipelines
    assert '"_id.user_id": user_id' in pipelines


def test_the_csv_columns_come_ticked_with_their_type_and_the_list_becomes_tables(
    root: Path,
) -> None:
    status, runner = run(root, "csv", ["probe_flag", "probe_regions"], YES, NO)

    assert status == 0
    assert 'Column("probe_flag", Boolean),' in text(root, scaffold.MOVIES_TABLE)
    assert 'movies["probe_flag"] = (source["probe_flag"] == "True").astype("boolean")' in text(
        root, scaffold.MOVIES_TRANSFORMER
    )
    assert '"probe_flag": [None] * 3,' in text(root, scaffold.ETL_TEST)
    assert '_link("movie_probe_regions", "probe_regions_id", "probe_regions")' in text(
        root, scaffold.MOVIES_TABLE
    )
    assert runner.commands == [["make", "schemas"]]


def test_only_the_csv_columns_the_project_does_not_use_are_offered(root: Path) -> None:
    offered = [column.name for column in wizard.Wizard(root, None, None)._csv_columns()]

    assert offered == ["probe_flag", "probe_regions"]


def test_a_write_takes_its_parameters_from_ticks(root: Path) -> None:
    status, runner = run(root, "write", "free", "probe_move", ["user_id", "location"], YES, NO)

    assert status == 0
    assert "def probe_move(self, user_id: UserId, location: GeoPoint) -> None:" in text(
        root, scaffold.MONGO_WRITER
    )
    assert runner.commands == []


def test_nothing_is_written_when_the_answer_is_no_and_undo_finds_nothing(root: Path) -> None:
    before = text(root, scaffold.READER_CONTRACT)

    status, _ = run(root, "read", "rating_years", None, None, NO, "quit")

    assert status == 0
    assert text(root, scaffold.READER_CONTRACT) == before
    assert scaffold.undo(root) == 1


def test_undo_from_the_menu_puts_the_files_back(root: Path) -> None:
    before = text(root, scaffold.WRITER_CONTRACT)
    run(root, "write", "free", "probe_undone", [], YES, NO)

    status, _ = run(root, "undo", None, "quit")

    assert status == 0
    assert text(root, scaffold.WRITER_CONTRACT) == before


@pytest.mark.parametrize(
    ("values", "kind"),
    [
        (["True", "False", ""], "bool"),
        (["12", "-3"], "int"),
        (["3000000000"], "bigint"),
        (["1.5", "2"], "float"),
        (["Released", "Rumored"], "str"),
        (["x" * 300], None),
        ([""], None),
    ],
)
def test_a_csv_column_type_comes_from_its_values(values: list[str], kind: str | None) -> None:
    assert wizard.CsvColumn("c", values).kind() == kind


def test_the_plain_prompts_ask_again_after_a_wrong_answer(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    replies = iter(["Bad Name", "good_name", "9", "2", "1, 9", "1,2", "y"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(replies))
    plain = wizard.PlainPrompter()
    choices = [("a", "first"), ("b", "second")]

    assert plain.text("Name", check=scaffold.parse_fields) == "good_name"
    assert plain.select("Pick", choices) == "b"
    assert plain.checkbox("Tick", choices) == ["a", "b"]
    assert plain.confirm("Sure?")
    assert capsys.readouterr().out.count("try again") == 3


def test_the_map_gives_the_joins_from_one_table_to_another() -> None:
    assert schema_map.join_path("ratings", "genres") == [
        "  FROM ratings",
        "  JOIN movies ON movies.movie_id = ratings.movie_id",
        "  JOIN movie_genres ON movies.movie_id = movie_genres.movie_id",
        "  JOIN genres ON genres.genre_id = movie_genres.genre_id",
    ]


def test_picked_tables_give_the_joins_of_both_databases() -> None:
    picked = ["people", "ratings"]

    assert schema_map.joins(picked) == [
        "FROM people",
        "JOIN cast_credits ON people.person_id = cast_credits.person_id",
        "JOIN movies ON movies.movie_id = cast_credits.movie_id",
        "JOIN ratings ON movies.movie_id = ratings.movie_id",
    ]
    steps = schema_map.mongo_steps(picked)
    assert steps[0] == "start from the people collection"
    assert '"localField": "credits.movie_id"' in steps[3]
    assert '"localField": "movies._id", "foreignField": "_id.movie_id"' in steps[5]


def test_an_embedded_list_needs_no_join_in_mongodb() -> None:
    steps = schema_map.mongo_steps(["movies", "genres"])

    assert steps == [
        "start from the movies collection",
        "genres: no join, it is genres, an embedded array: $unwind it for one genre per row",
    ]


def test_a_column_name_in_two_tables_comes_with_a_warning() -> None:
    lines = schema_map.shared_columns(["movies", "users"])

    assert lines[:2] == ["rating_count: in movies and users", "rating_sum: in movies and users"]
    assert "movies.rating_count AS movies_rating_count" in lines[3]
    assert schema_map.shared_columns(["people", "users"]) == []


def test_a_join_read_names_shared_columns_and_writes_both_queries() -> None:
    query = joins.JoinSelect(
        "movies.title, users.rating_count, movies.rating_count, genres.name",
        where="genres.name",
        planned="",
        order="movies_rating_count desc",
        limit="10",
    )

    assert query.aliases == ["title", "users_rating_count", "movies_rating_count", "genres_name"]
    assert query.planned() == "cls.GENRE"
    sql = query.sql()
    assert " JOIN users ON users.user_id = ratings.user_id" in sql
    assert " WHERE genres.name = :genres_name" in sql
    assert sql[-2:] == (", genres_name ASC", " LIMIT 10")
    pipeline = query.pipeline()
    assert pipeline.startswith('[{"$match": {"genres.name": genres_name}}')
    assert '"localField": "ratings._id.user_id"' in pipeline
    assert '"users_rating_count": {"$ifNull": ["$users.rating_count", None]}' in pipeline


def test_a_join_from_credits_keeps_only_their_type() -> None:
    query = joins.JoinSelect(
        "cast_credits.character_name, people.name", where="", planned="", order="", limit=""
    )

    assert query.collection == "credits"
    assert query.pipeline().startswith('[{"$match": {"type": "cast"}}')
    assert '"character_name": {"$ifNull": ["$character", None]}' in query.pipeline()


@pytest.mark.parametrize(
    ("select", "where"),
    [
        ("movies.release_date", ""),
        ("users.location", ""),
        ("movies.nothing", ""),
        ("cast_credits.person_id, crew_credits.job", ""),
        ("movies.title", "movies.runtime"),
    ],
)
def test_a_join_read_refuses_what_it_cannot_compare(select: str, where: str) -> None:
    with pytest.raises(scaffold.ScaffoldError):
        joins.JoinSelect(select, where=where, planned="", order="", limit="").planned()


def test_the_wizard_join_needs_only_ticks(root: Path) -> None:
    status, _ = run(
        root,
        *("read", "join", None, ["people", "movies"], "list"),
        *(["people.name", "movies.title"], ["people.person_id"], "title", "asc", "10"),
        *("probe_join", YES, NO, NO),
    )

    assert status == 0
    reader = text(root, scaffold.MONGO_READER)
    assert "self._people = database[PeopleCollection.NAME]" in reader
    assert "rows = self._people.aggregate(MongoPipelines.probe_join(person_id))" in reader
    assert '"R' in text(root, scaffold.PLANNED)
    assert "lambda: store.probe_join(inputs.person_id)" in text(root, scaffold.PLANNED)


def test_a_free_read_is_not_run_before_its_sql_is_written(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, runner = run(
        root,
        *("read", "free", None, ["movies"], "probe_free", "title"),
        *([], "movies", YES, NO),
    )

    assert status == 0
    assert runner.commands == []
    assert "is not ready to run yet" in capsys.readouterr().out


def test_the_wizard_join_can_count_per_actor(root: Path) -> None:
    status, _ = run(
        root,
        *("read", "join", None, ["people", "movies"], "group", ["people.name"]),
        *("count", None, YES, "avg", "movies.runtime", None, NO),
        *([], YES, None, None, "10", "probe_per_actor", YES, NO, NO),
    )

    assert status == 0
    sql = text(root, scaffold.MYSQL_QUERIES)
    assert '" GROUP BY people.name"' in sql
    assert '", COUNT(*) AS total"' in sql
    pipelines = text(root, scaffold.MONGO_PIPELINES)
    assert '"$group": {"_id": {"people_name": "$name"}' in pipelines
    assert '"avg_runtime_top": {"$sum": "$movies.runtime"}' in pipelines


def test_a_grouped_join_refuses_a_sum_of_text() -> None:
    with pytest.raises(scaffold.ScaffoldError):
        joins.JoinSelect(
            "people.name", where="", planned="", order="", limit="", measures="n=sum:movies.title"
        )


def test_a_ready_write_changes_a_movie_value_and_is_tried_on_both_databases(
    root: Path,
) -> None:
    status, runner = run(root, "write", "movie_field", "budget", "probe_budget", YES, NO, YES)

    assert status == 0
    assert '"UPDATE movies SET budget = :value WHERE movie_id = :movie_id"' in text(
        root, scaffold.MYSQL_QUERIES
    )
    mongo = text(root, scaffold.MONGO_WRITER)
    assert "stored = Int64(value)" in mongo
    assert "from bson import Int64" in mongo
    steps = text(root, scaffold.TIMED_STEPS)
    assert '"W6",' in steps
    assert "lambda: store.probe_budget(new_movie.movie_id, 100)," in steps
    assert runner.commands == [
        ["make", "time", "ARGS=--only W6 --runs 2 --warmup 0 --label check"],
        ["make", "verify"],
    ]


def test_moving_a_user_also_moves_the_copy_in_their_ratings(root: Path) -> None:
    status, _ = run(root, "write", "move_user", "probe_move_user", YES, NO, NO)

    assert status == 0
    mongo = text(root, scaffold.MONGO_WRITER)
    assert 'own_ratings, {"$set": {"location": point}}, session=session' in mongo
    assert "S608" in text(root, scaffold.MYSQL_QUERIES)


def test_renaming_a_genre_renames_the_copy_inside_each_movie(root: Path) -> None:
    status, _ = run(root, "write", "rename_genre", "probe_rename", YES, NO, NO)

    assert status == 0
    mongo = text(root, scaffold.MONGO_WRITER)
    assert '{"$set": {"genres.$[genre].name": new_name}}' in mongo
    steps = text(root, scaffold.TIMED_STEPS)
    assert 'teardown=lambda: store.probe_rename(GenreId(16), "Animation")' in steps


def test_a_totals_column_cannot_be_changed_by_a_ready_write() -> None:
    with pytest.raises(scaffold.ScaffoldError):
        writes.movie_field("probe", "rating_count")


def test_a_join_with_no_filter_warns_and_asks_again(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, _ = run(
        root,
        *("read", "join", None, ["ratings", "users"], "list", ["ratings.rating"]),
        *([], NO, ["ratings.user_id"], None, None, "10", "probe_filtered", NO, "quit"),
    )

    assert status == 0
    assert "with no filter, MongoDB joins EVERY document" in capsys.readouterr().out


def test_the_plain_tick_list_asks_again_when_nothing_is_ticked(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    replies = iter(["", "2"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(replies))

    picked = wizard.PlainPrompter().checkbox("Tick", [("a", ""), ("b", "")], required=True)

    assert picked == ["b"]
    assert "nothing chosen" in capsys.readouterr().out


def test_a_new_table_takes_ticked_csv_columns_and_a_mongodb_shape(root: Path) -> None:
    status, runner = run(
        root, "table", ["probe_flag", "homepage"], "movie_probe", "collection", YES, NO
    )

    assert status == 0
    assert 'Column("probe_flag", Boolean),' in text(root, scaffold.MOVIES_TABLE)
    assert (root / scaffold.MONGO_COLLECTIONS_DIR / "MovieProbeCollection.py").exists()
    assert runner.commands == [["make", "schemas"]]
