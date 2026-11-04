from __future__ import annotations

import pytest

from reldoc.framework.core.errors.DuplicateRatingError import DuplicateRatingError
from reldoc.framework.core.errors.DuplicateRecordError import DuplicateRecordError
from reldoc.framework.core.errors.InvalidValueError import InvalidValueError
from reldoc.framework.core.errors.NotFoundError import NotFoundError
from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.core.errors.QualityGateError import QualityGateError
from reldoc.framework.core.errors.ReldocError import ReldocError
from reldoc.framework.core.errors.ServiceUnavailableError import ServiceUnavailableError
from reldoc.framework.core.errors.WorkloadError import WorkloadError

_ALL: list[type[ReldocError]] = [
    WorkloadError,
    PipelineError,
    DuplicateRatingError,
    DuplicateRecordError,
    InvalidValueError,
    NotFoundError,
    QualityGateError,
    ServiceUnavailableError,
]


@pytest.mark.parametrize(
    ("error", "parent"),
    [
        (ReldocError, Exception),
        (WorkloadError, ReldocError),
        (PipelineError, ReldocError),
        (DuplicateRatingError, WorkloadError),
        (DuplicateRecordError, WorkloadError),
        (InvalidValueError, WorkloadError),
        (NotFoundError, WorkloadError),
        (QualityGateError, PipelineError),
        (ServiceUnavailableError, ReldocError),
    ],
)
def test_hierarchy(error: type[Exception], parent: type[Exception]) -> None:
    assert error.__bases__ == (parent,)


@pytest.mark.parametrize("error", _ALL)
def test_every_error_is_caught_as_an_reldoc_error(error: type[ReldocError]) -> None:
    with pytest.raises(ReldocError):
        raise error


def test_workload_and_pipeline_errors_are_separate_families() -> None:
    assert not issubclass(QualityGateError, WorkloadError)
    assert not issubclass(NotFoundError, PipelineError)


def test_every_error_has_its_own_class_name() -> None:
    names = [error.__name__ for error in _ALL]

    assert len(names) == len(set(names))


@pytest.mark.parametrize("error", [ReldocError, *_ALL])
def test_every_error_is_documented(error: type[ReldocError]) -> None:
    assert error.__doc__
    assert error.__doc__.strip()


def test_errors_keep_their_message() -> None:
    assert str(NotFoundError("movie 42")) == "movie 42"
