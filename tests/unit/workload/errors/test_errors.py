from __future__ import annotations

from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.core.errors.QualityGateError import QualityGateError
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.errors.WorkloadError import WorkloadError


def test_workload_and_pipeline_errors_are_separate_families() -> None:
    assert not issubclass(QualityGateError, WorkloadError)
    assert not issubclass(NotFoundError, PipelineError)


def test_the_factories_name_what_was_not_found() -> None:
    assert str(NotFoundError.movie(42)) == "movie 42"
    assert str(NotFoundError.user(7)) == "user 7"
    assert str(NotFoundError.rating(7, 42)) == "rating of user 7 for movie 42"
    assert str(NotFoundError.cast_of(42)) == "a person in the cast of movie 42"
