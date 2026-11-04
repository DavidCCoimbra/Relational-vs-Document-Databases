from __future__ import annotations

import pytest

from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.core.errors.QualityGateError import QualityGateError
from reldoc.framework.core.errors.ReldocError import ReldocError
from reldoc.workload.errors.DuplicateRatingError import DuplicateRatingError
from reldoc.workload.errors.DuplicateRecordError import DuplicateRecordError
from reldoc.workload.errors.InvalidValueError import InvalidValueError
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.errors.WorkloadError import WorkloadError

_ALL: list[type[WorkloadError]] = [
    WorkloadError,
    DuplicateRatingError,
    DuplicateRecordError,
    InvalidValueError,
    NotFoundError,
]


@pytest.mark.parametrize(
    ("error", "parent"),
    [
        (WorkloadError, ReldocError),
        (DuplicateRatingError, WorkloadError),
        (DuplicateRecordError, WorkloadError),
        (InvalidValueError, WorkloadError),
        (NotFoundError, WorkloadError),
    ],
)
def test_hierarchy(error: type[Exception], parent: type[Exception]) -> None:
    assert error.__bases__ == (parent,)


@pytest.mark.parametrize("error", _ALL)
def test_every_error_is_caught_as_an_reldoc_error(error: type[WorkloadError]) -> None:
    with pytest.raises(ReldocError):
        raise error


def test_workload_and_pipeline_errors_are_separate_families() -> None:
    assert not issubclass(QualityGateError, WorkloadError)
    assert not issubclass(NotFoundError, PipelineError)


def test_every_error_has_its_own_class_name() -> None:
    names = [error.__name__ for error in _ALL]

    assert len(names) == len(set(names))


def test_errors_keep_their_message() -> None:
    assert str(NotFoundError("movie 42")) == "movie 42"


def test_the_factories_name_what_was_not_found() -> None:
    assert str(NotFoundError.movie(42)) == "movie 42"
    assert str(NotFoundError.user(7)) == "user 7"
    assert str(NotFoundError.rating(7, 42)) == "rating of user 7 for movie 42"
    assert str(NotFoundError.cast_of(42)) == "a person in the cast of movie 42"
