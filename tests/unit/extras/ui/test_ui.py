from __future__ import annotations

import io
import json
import tarfile
import zipfile
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from streamlit.testing.v1 import AppTest

from reldoc.extras.ui.library.DocLibrary import DocLibrary
from reldoc.extras.ui.library.UmlDiagram import UmlDiagram
from reldoc.extras.ui.library.UmlModel import UmlModel
from reldoc.extras.ui.playground.dtos.PlaygroundInputsDto import PlaygroundInputsDto
from reldoc.extras.ui.playground.PlaygroundQueries import PlaygroundQueries
from reldoc.extras.ui.playground.QuerySource import QuerySource
from reldoc.extras.ui.sessions.CodeArchive import CodeArchive
from reldoc.extras.ui.sessions.SessionCatalog import SessionCatalog
from reldoc.extras.ui.sessions.SessionReports import SessionReports
from reldoc.extras.ui.walkthrough.WalkDiagram import WalkDiagram
from reldoc.extras.ui.walkthrough.Walkthroughs import Walkthroughs

SESSION = "2026_11_04_220611_level-1_9f6ae4b39926"
OTHER = "2026_11_04_230000_level-1-monitoring_9f6ae4b39926"
APP = Path(__file__).parents[4] / "src" / "reldoc" / "extras" / "ui" / "ResultsApp.py"


def save(folder: Path, name: str, body: dict[str, Any]) -> None:
    (folder / name).write_text(json.dumps(body), encoding="utf-8")


def timing(session: str, *, optimized: bool, r9: float) -> dict[str, Any]:
    rows = [
        {"operation": op, "target": target, "p50_ms": ms, "p95_ms": ms * 1.2, "runs": 30}
        for op, mysql, mongo in (("R9", r9, r9 * 5), ("W1", 3.5, 2.5))
        for target, ms in (("mysql", mysql), ("mongo", mongo))
    ]
    improvements = {"stored_average": True} if optimized else None
    return {"session": session, "parameters": {"improvements": improvements}, "summary": rows}


@pytest.fixture
def manifests(tmp_path: Path) -> Path:
    folder = tmp_path / "manifests"
    for name in (SESSION, OTHER):
        (folder / name).mkdir(parents=True)
    session = folder / SESSION
    (session / "progress.log").write_text(
        "22:06:11  start  01-rebuild\n22:07:21  done   01-rebuild\n"
        "22:07:21  start  02-answers\n22:07:24  failed 02-answers: see x.log\n",
        encoding="utf-8",
    )
    (session / "01-rebuild.log").write_text("loaded", encoding="utf-8")
    (session / "finished").touch()
    save(folder, "2026_11_04_220700_time-100k.json", timing(SESSION, optimized=False, r9=19.7))
    save(folder, "2026_11_04_220800_time-100k.json", timing(SESSION, optimized=True, r9=8.5))
    save(folder, "2026_11_04_230100_time-100k.json", timing(OTHER, optimized=False, r9=21.0))
    answer = {"operation": "R9", "mysql": [{"genre": "War", "rating_count": 3}], "same": True}
    answer["mongo"] = answer["mysql"]
    save(
        folder,
        "2026_11_04_220650_answers-100k.json",
        {"session": SESSION, "parameters": {"inputs": {"movie_id": 13}}, "answers": [answer]},
    )
    save(
        folder,
        "2026_11_04_220640_verify.json",
        {"session": SESSION, "checks": [{"name": "counts", "passed": True, "detail": "5"}]},
    )
    return folder


def test_the_catalog_reads_each_session_from_its_name(manifests: Path) -> None:
    sessions = SessionCatalog(manifests).sessions()

    assert [s.name for s in sessions] == [OTHER, SESSION]
    assert sessions[0].monitoring is True
    assert (sessions[1].level, sessions[1].finished, sessions[1].code_version) == (
        "1",
        True,
        "9f6ae4b39926",
    )


def test_the_steps_keep_their_time_and_a_failure(manifests: Path) -> None:
    catalog = SessionCatalog(manifests)
    session = catalog.sessions()[1]

    steps = catalog.steps(session)

    assert [(s.name, s.status, s.seconds) for s in steps] == [
        ("01-rebuild", "done", 70),
        ("02-answers", "FAILED", None),
    ]
    assert catalog.log(session, "01-rebuild") == "loaded"


def test_the_reports_of_one_session_never_mix_with_another(manifests: Path) -> None:
    times = SessionReports(manifests, SESSION).times()

    r9 = times[(times["operation"] == "R9") & (times["target"] == "mysql")]
    assert sorted(zip(r9["state"], r9["p50_ms"], strict=True)) == [("after", 8.5), ("before", 19.7)]


def render_page(page: str, manifests: str) -> None:
    import importlib  # noqa: PLC0415 - AppTest runs this function as its own script
    from pathlib import Path  # noqa: PLC0415

    from reldoc.extras.ui.sessions.SessionCatalog import SessionCatalog  # noqa: PLC0415

    folder = Path(manifests)
    catalog = SessionCatalog(folder)
    module = importlib.import_module(f"reldoc.extras.ui.views.{page}")
    getattr(module, page)(catalog, folder).render(catalog.sessions()[1])


@pytest.mark.parametrize(
    "page",
    [
        "OverviewPage",
        "TimesPage",
        "AnswersPage",
        "VerifyPage",
        "StepsPage",
        "ComparePage",
        "HistoryPage",
        "MeasurementsPage",
        "PlaygroundPage",
        "WalkthroughPage",
        "DocsPage",
        "UmlPage",
    ],
)
def test_every_page_draws_a_session_without_errors(manifests: Path, page: str) -> None:
    app = AppTest.from_function(render_page, args=(page, str(manifests)), default_timeout=30).run()

    assert not app.exception, app.exception


def test_the_app_opens_on_the_newest_session(
    manifests: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RELDOC_DATA_DIR", str(manifests.parent))

    app = AppTest.from_file(str(APP), default_timeout=30).run()

    assert not app.exception, app.exception
    chosen = app.sidebar.selectbox[0].value
    assert chosen is not None
    assert chosen.name == OTHER


def test_the_code_of_two_versions_says_what_changed(tmp_path: Path) -> None:
    for version, files in (
        ("aaa", {"a.py": "x = 1\n", "gone.py": ""}),
        ("bbb", {"a.py": "x = 2\n", "new.py": ""}),
    ):
        source = tmp_path / version
        source.mkdir()
        for name, text in files.items():
            (source / name).write_text(text, encoding="utf-8")
        with tarfile.open(tmp_path / f"2026_11_04_000000_{version}.tar.gz", "w:gz") as archive:
            for name in files:
                archive.add(source / name, f"./{name}")
    code = CodeArchive(tmp_path)

    assert code.changes("aaa", "bbb") == {
        "changed": ["a.py"],
        "added": ["new.py"],
        "removed": ["gone.py"],
    }
    assert "-x = 1\n+x = 2" in code.diff("aaa", "bbb", "a.py")


def test_a_session_downloads_with_its_reports_and_logs_only(manifests: Path) -> None:
    archive = zipfile.ZipFile(io.BytesIO(SessionReports(manifests, SESSION).archive()))

    names = archive.namelist()
    assert "session/progress.log" in names
    assert "reports/2026_11_04_220700_time-100k.json" in names
    assert "reports/2026_11_04_230100_time-100k.json" not in names, "another session's report"


@pytest.mark.parametrize("operation", list(PlaygroundQueries.TITLES))
def test_each_playground_query_asks_the_store_what_the_timing_asks(operation: str) -> None:
    store = MagicMock()

    PlaygroundQueries.call(operation)(store, PlaygroundInputsDto())

    assert [c[0] for c in store.method_calls] == [QuerySource.METHODS[operation]]


def test_every_operation_shows_the_code_of_both_stores() -> None:
    for operation in QuerySource.METHODS:
        mysql, mongo = QuerySource.of(operation)
        assert f"def {QuerySource.METHODS[operation]}" in mysql
        assert f"def {QuerySource.METHODS[operation]}" in mongo


@pytest.mark.parametrize("flow", list(Walkthroughs.FLOWS))
def test_every_step_of_a_walkthrough_shows_code_that_exists(flow: str) -> None:
    steps = Walkthroughs.FLOWS[flow]

    for step in steps:
        if step.code is not None:
            assert WalkDiagram.source(step), step.code
    assert steps[0].layer == "entry"
    assert steps[-1].layer == "exit"


def test_the_diagram_lights_the_current_step_and_the_path_before_it() -> None:
    steps = Walkthroughs.FLOWS[next(iter(Walkthroughs.FLOWS))]

    dot = WalkDiagram.dot(steps, 2)

    assert 'n2 [label="' in dot
    assert '#ff7f0e", style="rounded,filled,bold"' in dot
    assert 'n1 -> n2 [color="#ff7f0e"]' in dot
    assert 'n2 -> n3 [color="#bdbdbd"]' in dot


def test_a_doc_link_opens_in_the_app_and_a_code_link_shows_its_path(tmp_path: Path) -> None:
    (tmp_path / "docs" / "a").mkdir(parents=True)
    (tmp_path / "src" / "reldoc" / "pkg").mkdir(parents=True)
    (tmp_path / "src" / "reldoc" / "pkg" / "README.md").write_text("# pkg", encoding="utf-8")
    (tmp_path / "docs" / "a" / "page.md").write_text(
        "See [other](../b.md#top) and [code](../../src/reldoc/pkg/X.py).\n\n"
        "```mermaid\nflowchart LR\n  A --> B\n```\nAfter.",
        encoding="utf-8",
    )
    (tmp_path / "docs" / "b.md").write_text("# b", encoding="utf-8")
    library = DocLibrary(tmp_path)

    blocks = library.blocks("docs/a/page.md")

    assert library.pages() == ["docs/a/page.md", "docs/b.md", "src/reldoc/pkg/README.md"]
    assert [kind for kind, _ in blocks] == ["markdown", "mermaid", "markdown"]
    assert "[other](?doc=docs/b.md#top)" in blocks[0][1]
    assert "code (`src/reldoc/pkg/X.py`)" in blocks[0][1]
    assert blocks[1][1].startswith("flowchart LR")


def test_the_class_diagram_is_read_from_the_code() -> None:
    classes = UmlModel(APP.parents[2]).classes()
    by_name = {c.name: c for c in classes}

    assert by_name["IMovieReader"].kind == "interface"
    assert by_name["ComposedStoreBase"].kind == "abstract"
    assert by_name["AnswerDto"].kind == "dto"
    assert "IMovieReader" in by_name["MySQLMovieReader"].parents
    assert "Workbench" in by_name["QueryAnswers"].uses

    diagram = UmlDiagram.of(classes, "workload/mysql")

    assert diagram.startswith("classDiagram")
    assert "IMovieReader <|-- MySQLMovieReader" in diagram
    assert "class IMovieReader:::outside" in diagram
