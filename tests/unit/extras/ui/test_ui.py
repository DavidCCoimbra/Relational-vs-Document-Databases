from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from reldoc.extras.ui.sessions.SessionCatalog import SessionCatalog
from reldoc.extras.ui.sessions.SessionReports import SessionReports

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
        "MeasurementsPage",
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
